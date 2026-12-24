#!/bin/sh
# Download the open sources into data/raw (about 120 MB), then build data/ows.sqlite.
set -e
cd "$(dirname "$0")/.."
mkdir -p data/raw/ult data/raw/ust
B="https://raw.githubusercontent.com/STEPBible/STEPBible-Data/master/Translators%20Amalgamated%20OT%2BNT"
curl -sfL -o data/raw/tagnt-mat-jhn.txt "$B/TAGNT%20Mat-Jhn%20-%20Translators%20Amalgamated%20Greek%20NT%20-%20STEPBible.org%20CC-BY.txt"
curl -sfL -o data/raw/tagnt-act-rev.txt "$B/TAGNT%20Act-Rev%20-%20Translators%20Amalgamated%20Greek%20NT%20-%20STEPBible.org%20CC-BY.txt"
for f in 41-MAT 42-MRK 43-LUK 44-JHN 45-ACT 46-ROM 47-1CO 48-2CO 49-GAL 50-EPH 51-PHP 52-COL 53-1TH 54-2TH \
         55-1TI 56-2TI 57-TIT 58-PHM 59-HEB 60-JAS 61-1PE 62-2PE 63-1JN 64-2JN 65-3JN 66-JUD 67-REV; do
  curl -sfL -o "data/raw/ult/$f.usfm" "https://git.door43.org/unfoldingWord/en_ult/raw/branch/master/$f.usfm"
  curl -sfL -o "data/raw/ust/$f.usfm" "https://git.door43.org/unfoldingWord/en_ust/raw/branch/master/$f.usfm"
done
curl -sfL -o data/raw/bsb_tables.xlsx https://bereanbible.com/bsb_tables.xlsx
# Brown-Driver-Briggs (Open Scriptures Hebrew Lexicon, CC BY 4.0; BDB text public domain) for the Hebrew Word Study
mkdir -p data/raw/lexicon
curl -sfL -o data/raw/lexicon/oshb-bdb.xml https://raw.githubusercontent.com/openscriptures/HebrewLexicon/master/BrownDriverBriggs.xml
# Clear-Bible word alignments (CC BY 4.0; the target text's own licence is in each toml): scripts/import_clear_alignments.py
C="https://raw.githubusercontent.com/Clear-Bible/Alignments/main/data"
mkdir -p data/raw/clear/spa/RV09
for f in alignments/RV09/SBLGNT-RV09-manual.json alignments/RV09/SBLGNT-RV09-manual.toml targets/RV09/nt_RV09.tsv; do
  curl -sfL -o "data/raw/clear/spa/RV09/$(basename $f)" "$C/spa/$f"
done
# UBS open dictionaries (CC BY-SA 4.0), English: senses for the Word Study pages (scripts/export_ubs.py)
U="https://raw.githubusercontent.com/ubsicap/ubs-open-license/main/dictionaries"
curl -sfL -o data/raw/lexicon/ubs-greek-en.json "$U/greek/JSON/UBSGreekNTDic-v1.1-en.JSON"
curl -sfL -o data/raw/lexicon/ubs-hebrew-en.json "$U/hebrew/JSON/UBSHebrewDic-v0.9.4-en.JSON"
# Abbott-Smith definitions (STEPBible TBESG, CC BY 4.0) for the Greek Word Study; only excerpts are published, not this file
mkdir -p data/raw/tbesg
curl -sfL -o data/raw/tbesg/tbesg.txt "https://raw.githubusercontent.com/STEPBible/STEPBible-Data/master/Lexicons/TBESG%20-%20Translators%20Brief%20lexicon%20of%20Extended%20Strongs%20for%20Greek%20-%20STEPBible.org%20CC%20BY.txt"
mkdir -p data/raw/tipnr
curl -sfL -o data/raw/tipnr/tipnr.txt "https://raw.githubusercontent.com/STEPBible/STEPBible-Data/master/Proper%20Nouns/TIPNR%20-%20Translators%20Individualised%20Proper%20Names%20with%20all%20References%20-%20STEPBible.org%20CC%20BY.txt"
python3 -I scripts/bsb_xlsx_to_tsv.py data/raw/bsb_tables.xlsx data/raw/bsb.tsv
PYTHONPATH=src python3 -m ows.build
mkdir -p data/raw/xref data/raw/tn
curl -sfL -o data/raw/xref/cross-references.zip https://a.openbible.info/data/cross-references.zip
(cd data/raw/xref && unzip -oq cross-references.zip)
for b in MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV; do
  curl -sfL -o "data/raw/tn/tn_$b.tsv" "https://git.door43.org/unfoldingWord/en_tn/raw/branch/master/tn_$b.tsv"
done
PYTHONPATH=src python3 -m ows.build
# MTS stage (b) context notes (mts/build_context_notes.py): Translation Words Links and articles, MACULA Greek trees.
mkdir -p data/raw/twl data/raw/tw data/raw/macula
for b in MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV; do
  curl -sfL -o "data/raw/twl/twl_$b.tsv" "https://git.door43.org/unfoldingWord/en_twl/raw/branch/master/twl_$b.tsv"
done
curl -sfL -o data/raw/tw/en_tw.zip https://git.door43.org/unfoldingWord/en_tw/archive/master.zip && (cd data/raw/tw && unzip -oq en_tw.zip)
M="https://raw.githubusercontent.com/Clear-Bible/macula-greek/main/SBLGNT/lowfat"
for f in 01-matthew 02-mark 03-luke 04-john; do curl -sfL -o "data/raw/macula/$f.xml" "$M/$f.xml"; done
curl -sfL -o data/raw/macula/LICENSE.md https://raw.githubusercontent.com/Clear-Bible/macula-greek/main/LICENSE.md
mkdir -p data/raw/tahot
for f in Gen-Deu Jos-Est Job-Sng Isa-Mal; do
  curl -sfL -o "data/raw/tahot/tahot-$f.txt" "$B/TAHOT%20$f%20-%20Translators%20Amalgamated%20Hebrew%20OT%20-%20STEPBible.org%20CC%20BY.txt"
done
PYTHONPATH=src python3 -m ows.build

# Japanese Freedom Bible review (scripts/jpnm_review_table.py). Each source in its own directory.
mkdir -p data/raw/jpnm data/raw/byz-rp data/raw/jpn-kougo data/raw/urdoucv
curl -sSL -o data/raw/jpnm/jpnm_usfm.zip https://ebible.org/Scriptures/jpnm_usfm.zip && unzip -o -q data/raw/jpnm/jpnm_usfm.zip -d data/raw/jpnm/usfm
# Biblica Open Urdu Contemporary Version (CC BY-SA 4.0), for the Study Workspace; kept in its own folder (scripts/build_workspace.py)
curl -sSL -o data/raw/urdoucv/urdoucv_usfm.zip https://ebible.org/Scriptures/urdoucv_usfm.zip && unzip -o -q data/raw/urdoucv/urdoucv_usfm.zip -d data/raw/urdoucv/usfm
# Biblica Open Nova Bíblia Viva (Portuguese, CC BY-SA 4.0): John 3:16-17 of the learning app (frontends/learn/text-por-onbv.json)
mkdir -p data/raw/poronbv-usfm && curl -sSL -o data/raw/poronbv-usfm/poronbv_usfm.zip https://ebible.org/Scriptures/poronbv_usfm.zip
# The public domain Chinese Union Version, Louis Segond 1910 and Reina-Valera 1909 (the Study Workspace opens on the French one).
mkdir -p data/raw/cmn-cu89s data/raw/fraLSG data/raw/spaRV1909 data/raw/cmncbs data/raw/spapddpt
# and the modern texts it opens on in Chinese and Spanish: Open Chinese Contemporary Bible (CC BY-SA 4.0), Palabra de Dios para ti (CC BY 4.0)
for t in cmncbs spapddpt; do curl -sSL -o data/raw/$t/${t}_usfm.zip https://ebible.org/Scriptures/${t}_usfm.zip && unzip -o -q data/raw/$t/${t}_usfm.zip -d data/raw/$t/usfm; done
curl -sSL -o data/raw/spaRV1909/spaRV1909_usfm.zip https://ebible.org/Scriptures/spaRV1909_usfm.zip && unzip -o -q data/raw/spaRV1909/spaRV1909_usfm.zip -d data/raw/spaRV1909/usfm
curl -sSL -o data/raw/cmn-cu89s/cmn-cu89s_usfm.zip https://ebible.org/Scriptures/cmn-cu89s_usfm.zip && unzip -o -q data/raw/cmn-cu89s/cmn-cu89s_usfm.zip -d data/raw/cmn-cu89s/usfm
curl -sSL -o data/raw/fraLSG/fraLSG_usfm.zip https://ebible.org/Scriptures/fraLSG_usfm.zip && unzip -o -q data/raw/fraLSG/fraLSG_usfm.zip -d data/raw/fraLSG/usfm
for b in MAT MAR LUK JOH ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAM 1PE 2PE 1JO 2JO 3JO JUD REV; do curl -sSL -o data/raw/byz-rp/$b.csv https://raw.githubusercontent.com/byztxt/byzantine-majority-text/master/editions/rp2018-2023/csv/strongs/with-parsing/$b.csv; done
# MTS passage context (mts/passage_context.py): unfoldingWord and STEPBible files at the commits the script names, so that
# a rebuild gives the same output, and the OpenBible cross references.
P=data/raw/mts-pinned; D=https://git.door43.org/unfoldingWord; mkdir -p $P/tw
for b in MAT MRK LUK JHN; do
  curl -sfL -o "$P/tn_$b.tsv" "$D/en_tn/raw/commit/efca024fa70f00dbaefefad9b82ef2e2255f77f2/tn_$b.tsv"
  curl -sfL -o "$P/twl_$b.tsv" "$D/en_twl/raw/commit/e202dc0d39c770fd5fc3d15679025fc2431a5191/twl_$b.tsv"
  curl -sfL -o "$P/tq_$b.tsv" "$D/en_tq/raw/commit/768b3530a79cfe5594a4af73f1e14e5e5d25ba10/tq_$b.tsv"
done
curl -sfL -o $P/tw/en_tw.zip "$D/en_tw/archive/10bdb978fda3a60236993e28e8de647180b8bb71.zip" && (cd $P/tw && unzip -oq en_tw.zip)
curl -sfL -o $P/tipnr.txt "https://raw.githubusercontent.com/STEPBible/STEPBible-Data/be4191f0082aeedddb0eff0c02c966292b2bd641/Proper%20Nouns/TIPNR%20-%20Translators%20Individualised%20Proper%20Names%20with%20all%20References%20-%20STEPBible.org%20CC%20BY.txt"
cp data/raw/xref/cross_references.txt $P/cross_references.txt
# MTS word order (mts/meaning.py --base Byz, mts/check_word_order.py): Robinson-Pierpont 2005, the edition TAGNT's Byz
# is based on (public domain), and SBLGNT (CC BY 4.0, Society of Biblical Literature and Logos Bible Software).
mkdir -p data/raw/byz-rp2005 data/raw/sblgnt
for b in MAT MAR LUK JOH ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAM 1PE 2PE 1JO 2JO 3JO JUD REV; do curl -sSL -o data/raw/byz-rp2005/$b.csv https://raw.githubusercontent.com/byztxt/byzantine-majority-text/master/editions/rp2005/csv/accented/no-variants/$b.csv; done
for b in Mark Luke John; do curl -sSL -o data/raw/sblgnt/$b.txt https://raw.githubusercontent.com/LogosBible/SBLGNT/master/data/sblgnt/text/$b.txt; done
curl -sSL -o data/raw/jpn-kougo/jpn-kougo.osis.xml https://raw.githubusercontent.com/seven1m/open-bibles/master/jpn-kougo.osis.xml
mkdir -p data/raw/engwebp && curl -sSL -o data/raw/engwebp/engwebp_vpl.zip https://ebible.org/Scriptures/engwebp_vpl.zip && unzip -o -q data/raw/engwebp/engwebp_vpl.zip -d data/raw/engwebp/vpl

# Study workspace (scripts/build_workspace.py): the Bungo-yaku and the KJV, both listed as public domain upstream.
mkdir -p data/raw/open-bibles
for f in jpn-bungo.osis.xml eng-kjv.osis.xml; do curl -sSL -o data/raw/open-bibles/$f https://raw.githubusercontent.com/seven1m/open-bibles/master/$f; done
# Lexicon panel: Abbott-Smith (1922, public domain TEI) and the STEPBible brief lexicon (CC BY 4.0).
mkdir -p data/raw/lexicon
curl -sSL -o data/raw/lexicon/abbott-smith.tei.xml https://raw.githubusercontent.com/translatable-exegetical-tools/Abbott-Smith/master/abbott-smith.tei.xml
curl -sSL -o data/raw/lexicon/tbesg.txt "https://raw.githubusercontent.com/STEPBible/STEPBible-Data/master/Lexicons/TBESG%20-%20Translators%20Brief%20lexicon%20of%20Extended%20Strongs%20for%20Greek%20-%20STEPBible.org%20CC%20BY.txt"
# 電網聖書 (Denmo Bible), 2002 draft, public domain by its makers' statement: 13 books, one Shift_JIS file per book.
mkdir -p data/raw/denmo && curl -sSL -o data/raw/denmo/den_olb.zip https://www.cozoh.org/denmo/20020303/den_olb.zip && unzip -o -q data/raw/denmo/den_olb.zip -d data/raw/denmo/olb
# MACULA Greek (CC BY 4.0): syntax data for the Word use panel. The semantic domain fields are not used.
mkdir -p data/raw/macula && curl -sSL -o data/raw/macula/macula-greek-SBLGNT.tsv https://raw.githubusercontent.com/Clear-Bible/macula-greek/main/SBLGNT/tsv/macula-greek-SBLGNT.tsv
# MACULA Greek syntax trees (lowfat XML, CC BY 4.0): the clause lines of the Structure panel
mkdir -p data/raw/macula/lowfat
for f in 01-matthew 02-mark 03-luke 04-john 05-acts 06-romans 07-1corinthians 08-2corinthians 09-galatians 10-ephesians \
         11-philippians 12-colossians 13-1thessalonians 14-2thessalonians 15-1timothy 16-2timothy 17-titus 18-philemon \
         19-hebrews 20-james 21-1peter 22-2peter 23-1john 24-2john 25-3john 26-jude 27-revelation; do
  [ -s "data/raw/macula/lowfat/$f.xml" ] || curl -sSL -o "data/raw/macula/lowfat/$f.xml" "https://raw.githubusercontent.com/Clear-Bible/macula-greek/main/SBLGNT/lowfat/$f.xml"
done
# Hebrew side of the same brief lexicon (CC BY 4.0): word class, relations and glosses for the Hebrew Word Study.
curl -sSL -o data/raw/lexicon/tbesh.txt "https://raw.githubusercontent.com/STEPBible/STEPBible-Data/master/Lexicons/TBESH%20-%20Translators%20Brief%20lexicon%20of%20Extended%20Strongs%20for%20Hebrew%20-%20STEPBible.org%20CC%20BY.txt"
# Root families for the Hebrew Word Study: the Open Scriptures Hebrew Bible lexical index (CC BY 4.0), which files every
# word under its BDB root. Pinned to the commit that last changed the file.
curl -sSL -o data/raw/lexicon/oshb-lexical-index.xml https://raw.githubusercontent.com/openscriptures/HebrewLexicon/565ee98f9ca6721932ddff276d804d47f2e0cae1/LexicalIndex.xml
# Commentary panel: Jamieson-Fausset-Brown and Adam Clarke, New Testament (about 500 small files).
python3 scripts/fetch_commentary.py
