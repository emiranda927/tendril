# Voice rules template

Write `~/.tendril/data/voice.md` in this shape during install (and again after a model refresh). Fill every number from `~/.tendril/data/profile.json` (per-audience means of the features in `tendril/voice/features.py`) and the `cv_auc` in `model.json`. Use their own short replies from `pairs.jsonl` as examples, 2 or 3 per audience. One page.

```markdown
# How <Name> texts

Measured from <N> sent texts, <start> to <end>. Voice model accuracy (AUC): <cv_auc>.

## Audiences

| Audience | Who | Habits there |
|---|---|---|
| partner | <names or "none"> | <words per text>, <! share>, <emoji or :) habit>; example: "<their text>" |
| family | <names> | ... |
| friends | everyone else 1:1 | ... |
| group | group chats | ... |

## Register

1. **Start and end.** <share starting with a capital>% start with a capital; <share with no end punctuation>% end with no punctuation; a final period in <share>%.
2. **Length.** About <words> words per text and <msgs> texts per reply.
3. **Questions.** <share with ?>% of replies ask something. <short or long?>
4. **Apostrophes.** <curly ’ / straight ' / skips them (dont, im)>.
5. **Commas.** <rate>.
6. **Emoji and emoticons.** <rate of each, and which ones they use most>.
7. **Laughing.** <lol / haha / lmao rate>.
8. **Openers they use:** <top 6 first words of their replies>.
9. **Exclamation marks:** <rate per audience>.

## Things they never do

- <anything at or near 0%: dashes, semicolons, ellipses, abbreviations like u/ur>
- Assistant phrasing (feel free, happy to help, sounds great!, let me know if).
```
