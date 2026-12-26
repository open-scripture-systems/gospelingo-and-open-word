# quiz-difficulty (1.1.2 with pull request 11, commit 175b240)

Options for multiple-choice questions, drawn from rings around the answer, by Kentaro Vadney, MIT licence (LICENSE in this folder).
Source: https://github.com/kvadney-insomniac/quiz-difficulty, file `dist/index.global.js`, built with `npm run build`, unchanged.

Used by the learning app (/learn/) for the choices of every question: words the learner has met come first, a new word is
asked with three choices, a settled one with three close ones, a missed one with two, and two choices never mean the same. The build copies it to
`site/learn/choices.js` (scripts/build_site.py) and the app's offline worker keeps it (frontends/learn/sw.js).
When pull request 11 is in a release of the library, take that release here.
