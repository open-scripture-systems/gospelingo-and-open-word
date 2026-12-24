"""Collect, compare and settle volunteer reviews of the draft 口語訳 to Greek links, with no backend.

    python3 scripts/settle_reviews.py SHEET.csv            # the Google Form's Sheet, exported as CSV
    python3 scripts/settle_reviews.py SHEET.csv --out DIR  # write the three files to DIR instead (a dry run)

Reviewers send their answers from the review page through the site's Google Form (page "kougo-review"); a settler
sends decisions the same way from the settle page (page "kougo-settle"). This script reads the Sheet export and:
  * keeps each reviewer's latest submission (by the name they typed), and drops test rows;
  * gives every link a status:
      agreed       two or more reviewers, all "right", at least one reading the Greek
      agreed-wrong two or more reviewers, all "wrong" (the link is withheld from readers)
      disagree     reviewers differ (right against wrong): goes to the settle queue
      needs-greek  all agree, but nobody read the Greek (English-meaning mode only)
      needs-more   fewer than two reviewers, or only "not sure" answers
      settled      a settler decided a disagreement (their decision is final)
  * writes data/kougo-align/review/reviewed-state.json (per link: status, final verdict, who), and
    verdicts-reconciled.csv, which scripts/build_workspace.py reads (it sorts after the per-reviewer files, so a
    reconciled or settled verdict wins over a single reviewer's);
  * writes review-page/settle.html: the queue for the third reviewer, both answers side by side with the verse;
  * prints percent agreement on links with two Greek readers, and the error rate with its sample size.
Nothing here sends anything or touches the live site.
"""
import csv
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import review_samples as rs  # noqa: E402

REVIEW = rs.REVIEW
SHEET = rs.SHEET50
SEND = "https://open-scripture-systems.github.io/review-send/"
TEST = re.compile(r"(^|\W)(test|テスト)(\W|$)", re.I)


def blocks(rows):
    """(kind, name, mode, date, timestamp, {no: (verdict, fix, note)}, sheet id) for every review or settle text in the
    Sheet. The sheet id is the header's second field: '1' for the 35-link page, '200a' to '200d' for the parts."""
    out = []
    for r in rows:
        msg, page = r.get("Message", ""), (r.get("Page") or "").strip()
        if page not in ("kougo-review", "kougo-settle"):
            continue
        lines = msg.splitlines()
        head = next((i for i, l in enumerate(lines) if l.startswith(("OWS-REVIEW|", "OWS-SETTLE|"))), None)
        if head is None:
            continue
        h = lines[head].split("|")
        kind = "settle" if h[0] == "OWS-SETTLE" else "review"
        name = (h[2] if len(h) > 2 else "").strip() or (r.get("Email (optional)") or "").strip()
        if not name or TEST.search(name) or TEST.search(r.get("Email (optional)") or "") or msg.upper().startswith("TEST"):
            continue
        mode = (h[3] if len(h) > 3 else "").strip() if kind == "review" else "greek"
        date = (h[4] if len(h) > 4 else h[3] if len(h) > 3 else "").strip()
        ans = {}
        for l in lines[head + 1:]:
            p = l.split("|")
            if len(p) >= 2 and p[0].strip().isdigit() and p[1].strip() in ("ok", "wrong", "unsure"):
                ans[int(p[0])] = (p[1].strip(), (p[2] if len(p) > 2 else "").strip(), (p[3] if len(p) > 3 else "").strip())
        out.append((kind, name, mode, date, r.get("Timestamp", ""), ans, (h[1] if len(h) > 1 else "").strip()))
    return out


def latest(bl, kind):
    """(name, sheet id) -> (mode, date, answers): a person's last submission of that kind for that page replaces the
    earlier ones; a person who sends two parts of the 200 keeps both."""
    by = {}
    for k, name, mode, date, ts, ans, sheet in bl:   # the Sheet lists rows in the order they arrived
        if k == kind:
            by[(name, sheet)] = (mode, date, ans)
    return by


def status(answers, settle):
    """answers: [(name, mode, verdict, fix, note)]; settle: (name, verdict, note) or None -> (status, final)."""
    if settle:
        return "settled", settle[1]
    firm = [a for a in answers if a[2] in ("ok", "wrong")]
    if len(firm) < 2:
        return "needs-more", None
    verdicts = {a[2] for a in firm}
    if len(verdicts) > 1:
        return "disagree", None
    v = verdicts.pop()
    if not any(a[1] == "greek" for a in firm):
        return "needs-greek", None
    return ("agreed" if v == "ok" else "agreed-wrong"), v


def reconcile(rows, sheet_rows):
    bl = blocks(rows)
    reviews, settles = latest(bl, "review"), latest(bl, "settle")
    part = {int(r["no"]): r.get("part", "") for r in sheet_rows}
    per = defaultdict(dict)
    for (name, sheet), (mode, date, ans) in reviews.items():
        for no, (v, fix, note) in ans.items():
            if rs.is_part(sheet) and part.get(no) != sheet:
                continue     # a part page answers only its own links
            per[no][name] = (name, mode, v, fix, note)   # one voice per person per link, from any page
    per = {no: list(by.values()) for no, by in per.items()}
    settled = {}
    for (name, _), (_, date, ans) in settles.items():
        for no, (v, _, note) in ans.items():
            if v in ("ok", "wrong"):
                settled[no] = (name, v, note)
    state = {}
    for row in sheet_rows:
        no = int(row["no"])
        st, final = status(per.get(no, []), settled.get(no))
        state[no] = {"status": st, "final": final, "ref": row["ref"], "g": row.get("g", ""), "strongs": row["strongs"], "ja": row["japanese_linked"],
                     "reviews": [{"name": a[0], "mode": a[1], "verdict": a[2], "fix": a[3], "note": a[4]} for a in per.get(no, [])],
                     "settled_by": settled[no][0] if no in settled else None,
                     "in200": bool(row.get("in200")), "doubt": no >= rs.FIRST_DOUBT, "kind": row.get("kind", "")}
    return state


def numbers(state):
    """Counts and rates. The batches of doubtful links are counted on their own: they were picked for being doubtful, so
    their share of wrong links says nothing about the rest."""
    doubt = [s for s in state.values() if s.get("doubt")]
    state = {no: s for no, s in state.items() if not s.get("doubt")}
    two = [s for s in state.values() if sum(1 for r in s["reviews"] if r["mode"] == "greek" and r["verdict"] in ("ok", "wrong")) >= 2]
    same = sum(1 for s in two if len({r["verdict"] for r in s["reviews"] if r["mode"] == "greek" and r["verdict"] in ("ok", "wrong")}) == 1)
    final = [s for s in state.values() if s["final"]]
    wrong = sum(1 for s in final if s["final"] == "wrong")
    out = {"links": len(state), "two_greek_readers": len(two), "agreement": (same / len(two)) if two else None,
           "decided": len(final), "wrong": wrong, "error_rate": (wrong / len(final)) if final else None,
           "by_status": {k: sum(1 for s in state.values() if s["status"] == k) for k in
                         ("agreed", "agreed-wrong", "settled", "disagree", "needs-greek", "needs-more")}}
    if doubt:
        out["doubt_batches"] = {"links": len(doubt), "decided": sum(1 for s in doubt if s["final"]),
                                "wrong": sum(1 for s in doubt if s["final"] == "wrong")}
    # The rate to publish: the 200-link random sample only (the queue rows of the 50 sheet are not random). It is
    # given with its 95% interval and the count still undecided; the rate per kind is a rough breakdown, not published.
    s200 = [s for s in state.values() if s.get("in200")]
    if s200:
        d = [s for s in s200 if s["final"]]
        w = sum(1 for s in d if s["final"] == "wrong")
        per_kind = Counter(s["kind"] for s in d)
        out["sample_200"] = {"links": len(s200), "decided": len(d), "wrong": w,
                             "error_rate": (w / len(d)) if d else None, "interval_95": rs.wilson(w, len(d)),
                             "by_kind_rough": {k: [sum(1 for s in d if s["kind"] == k and s["final"] == "wrong"), n]
                                               for k, n in sorted(per_kind.items())}}
    return out


def write_csv(state, path):
    cols = ["no", "ref", "g", "strongs", "japanese_linked", "verdict (ok / wrong / unsure)", "correct_japanese_if_wrong",
            "reviewer_note", "reviewer_name", "date", "mode"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for no, s in sorted(state.items()):
            if not s["final"]:
                continue
            who = s["settled_by"] or " + ".join(r["name"] for r in s["reviews"] if r["verdict"] == s["final"])
            w.writerow({"no": no, "ref": s["ref"], "g": s.get("g", ""), "strongs": s["strongs"], "japanese_linked": s["ja"],
                        "verdict (ok / wrong / unsure)": s["final"], "correct_japanese_if_wrong": "",
                        "reviewer_note": s["status"], "reviewer_name": "reconciled: " + who, "date": "", "mode": "greek"})


def settle_page(state, sheet_rows, path):
    """The third reviewer's queue: each disagreement with the verse, the Greek and both answers, and a send button that
    carries the decisions through the same Google Form (page "kougo-settle")."""
    info = {int(r["no"]): r for r in sheet_rows}
    queue = [no for no, s in sorted(state.items()) if s["status"] == "disagree"]
    V = {"ok": "正しい", "wrong": "違う", "unsure": "わからない"}
    items = []
    for no in queue:
        r, s = info[no], state[no]
        ans = "".join('<li><b>%s</b>（%s）：%s%s%s</li>' % (html.escape(a["name"]), "ギリシア語" if a["mode"] == "greek" else "英語の意味",
                       V.get(a["verdict"], a["verdict"]), ("、正しくは「%s」" % html.escape(a["fix"])) if a["fix"] else "",
                       ("、メモ：%s" % html.escape(a["note"])) if a["note"] else "") for a in s["reviews"])
        items.append('<section class="card" data-no="%d"><h2>%d. %s</h2><p class="ja">%s</p><p class="gr" lang="grc">%s</p>'
                     '<p class="small">ギリシア語：<span lang="grc">%s</span>（%s、%s）　対応づけた日本語：<b>%s</b></p><ul>%s</ul>'
                     '<div class="pick"><button data-v="ok">正しい</button><button data-v="wrong">違う</button></div>'
                     '<input class="note" placeholder="理由（短く、なくてもよい）"></section>' % (
                         no, no, html.escape(r["ref"]), html.escape(r["kougo_verse_with_link_marked"]), html.escape(r["greek_verse"]),
                         html.escape(r["greek_words"]), html.escape(r["lemma"]), html.escape(r["strongs"]), html.escape(r["japanese_linked"]), ans))
    page = """<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>裁定のページ | 口語訳 対応づけの確認</title>
<style>:root{--bg:#f6f5f1;--card:#fff;--ink:#1c1917;--mute:#57534e;--line:#d6d3d1;--accent:#24614a}
@media (prefers-color-scheme:dark){:root{--bg:#1c1917;--card:#292524;--ink:#f5f5f4;--mute:#d6d3d1;--line:#57534e;--accent:#6fbf9a}}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 system-ui,-apple-system,"Hiragino Sans",sans-serif;padding:24px max(16px,env(safe-area-inset-left,0px))}
main{max-width:720px;margin:0 auto;display:grid;gap:14px}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
h2{font-size:17px;margin:0 0 6px}.ja{font:18px/2 "Hiragino Mincho ProN",serif}.gr{font:18px/1.8 "Gentium Plus",serif}.small{font-size:14px;color:var(--mute)}
.pick{display:flex;gap:8px;margin:8px 0}.pick button,.send{font:inherit;font-weight:700;border:2px solid var(--line);background:var(--card);color:var(--ink);border-radius:10px;padding:10px 16px;cursor:pointer}
.pick button[aria-pressed=true]{border-color:var(--accent);color:var(--accent)}input.note,input#name{width:100%%;box-sizing:border-box;font:inherit;padding:8px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}
a.send{display:block;text-align:center;text-decoration:none;background:var(--accent);color:var(--card);border-color:var(--accent)}</style></head>
<body><main><h1>裁定のページ（3人目の確認）</h1>
<p>2人の答えが分かれた対応づけです。ギリシア語本文を読んで、どちらが正しいかを決めてください。決めた結果は、確認ページと同じ Google フォームに届きます。</p>
<label>お名前（必須）<input id="name" autocomplete="name"></label>
%s
<p class="small">%d 件</p><a class="send" id="send" href="#">裁定を送る</a></main>
<script>
(function(){var pick={},SEND=%s;
document.addEventListener('click',function(e){var b=e.target.closest('.pick button');if(b){var c=b.closest('.card');pick[c.dataset.no]=b.dataset.v;
c.querySelectorAll('.pick button').forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});}
if(e.target.id==='send'){var n=document.getElementById('name').value.trim();if(!n){e.preventDefault();alert('お名前を入れてください');return;}
var lines=['OWS-SETTLE|1|'+n.replace(/[|\\n]/g,' ')+'|'+new Date().toISOString().slice(0,10)];
document.querySelectorAll('.card').forEach(function(c){var v=pick[c.dataset.no];if(v)lines.push(c.dataset.no+'|'+v+'||'+c.querySelector('.note').value.replace(/[|\\n]/g,' '));});
var d={page:'kougo-settle',name:n,mode:'settle',count:(lines.length-1)+' 件',text:lines.join('\\n')};
var b=btoa(unescape(encodeURIComponent(JSON.stringify(d))));e.target.href=SEND+'#r='+b.replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,'');e.target.target='_blank';}});})();
</script></body></html>
""" % ("\n".join(items) or "<p>今は裁定の必要なものはありません。</p>", len(queue), json.dumps(SEND))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
    return len(queue)


def main():
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig", newline="")))
    sheet_rows = rs.all_rows()
    state = reconcile(rows, sheet_rows)
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else None
    review, page = (out, out / "settle.html") if out else (REVIEW, ROOT / "review-page" / "settle.html")
    review.mkdir(parents=True, exist_ok=True)
    (review / "reviewed-state.json").write_text(json.dumps({str(k): v for k, v in sorted(state.items())}, ensure_ascii=False, indent=1), encoding="utf-8")
    write_csv(state, review / "verdicts-reconciled.csv")
    q = settle_page(state, sheet_rows, page)
    n = numbers(state)
    print(json.dumps(n, ensure_ascii=False))
    print("settle queue:", q, "links ->", page)


if __name__ == "__main__":
    main()
