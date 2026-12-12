---
version: 1
slug: "web-content-learn-html"
primary_target: "web/content/learn.html"
related_targets: ["web/templates/layout.html"]
---

# Surface: Learn (course hub + lesson pages)

Mode: Read (lessons), with an Operate core (editor and grader). Routes: `/learn`, `/learn/<track>/<lesson>`.

Audience and job: beginners (Foundations track) and DSA learners (Algorithms track). They read a short lesson, run its examples, then solve graded problems that the real interpreter checks. Progress is kept in localStorage, with no accounts.

Constraints: inherit the site's world (web/style.css tokens, Inter + JetBrains Mono, dark and light themes, header and footer). Content comes from `web/course_content.py`, verified by `tests/test_course.py`. Server-rendered HTML must be readable without JavaScript. No kicker or eyebrow labels above headings.

## Direction contract

THESIS: The course is a judge bench. Every lesson ends in a real problem graded by the real interpreter, with a test-case table and a verdict. It refuses the category default of a video-plus-quiz course card grid with multiple-choice checks.

OWN-WORLD: The site's zinc ground (#09090b / #0f0f12), hairline #1e1e23 rules, Inter for reading, JetBrains Mono only for code, test data and verdict tables. The accent #7c9cff marks callouts and progress. The verdict colors are semantic only: #4ade80 Accepted, #f87171 Wrong answer and runtime errors, #fbbf24 compile errors. Verdict tables use tabular numerals.

STORY: The learner understands the idea from a short reading column and runs every example in place. They believe the checker is fair because it shows input, expected output and their output side by side. They submit, read the verdict, and move to the next lesson. A flag marks where they stopped.

FIRST VIEWPORT: The site header with Learn active. Under it, a 46px progress bar row: track › unit › lesson breadcrumb on the left, and the lesson's solved count with a thin accent progress bar on the right. Below that, two columns. Left (about 600px): the lesson title at 32px, a one-line meta row, then the reading column. Right: the problem bar (exercise tabs, Run and Submit), the editor, and a verdict panel showing a large verdict word and a test table (#, input, expected, your output, result). Primary action: Submit, at the top right of the editor.

FORM: Judge Bench, #5 on my ordered list (dealt lead). seed:133b50052d14ca3d. Raises: numbered callouts tie code lines to explanation sentences (from patent drawing); a "you stopped here" flag plus Resume (from cutting bench); unit bars in the course map sized by lesson count (from boxed manual).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
