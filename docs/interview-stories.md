# Interview stories

Real problems from this project, written down when they happen. Nothing here is invented.

Each story has the same shape:

- **Problem:** what went wrong
- **How we found it:** the clue
- **Fix:** what we changed, and what we tried that failed
- **Result:** the number before and after
- **Say it in 30 seconds:** the short version for an interview

## Which story answers which question

| Interview question | Story |
| --- | --- |
| What was the hardest part? | 2: Right paragraph, wrong rule |
| Tell me about a difficult bug | 3: The rows that forgot their name, or 4: The heading that leaked |
| When did the textbook advice not work? | 5: Hybrid search made it worse |
| Tell me about a decision you changed | 1: The PDFs |
| How do you know your tests are good? | 6: 100 percent was a warning |
| How do you handle "I do not know"? | 7: The limit that could not work |
| A bug that your tests did not find? | 8: The fix that passed its test and did not work |
| How do you compare two models fairly? | 11: One prompt, two directions |
| How do you know your measurement is right? | 12: The clock that counted twice |
| Tell me about moving from a mock to the real thing | 10: Right answers in the bin |
| Did you decide not to build something? | 9: The reranker we did not add |

---

## Story 1: The PDFs we could not download

- **Problem:** the plan was to read RBI's PDFs. The PDF server closed the connection when our script asked for one.
- **How we found it:** before planning the work, we tested one PDF and one web page of the same rule. The PDF failed. The web page loaded in under a second.
- **Fix:** use the web pages. We did not try to get around the block.
- **Result:** a simpler system. The page already has chapters and paragraph numbers as text, which is what citations need.
- **Say it in 30 seconds:** "I tested the data source before designing around it. The PDFs were blocked for scripts, but the web version had the same rule with better structure. That removed the whole PDF-reading step."

## Story 2: Right paragraph, wrong rule

- **Problem:** RBI has almost the same rule for commercial banks, NBFCs, small finance banks and payments banks. The basic version often put the wrong institution's rule in front of the model. Such an answer looks perfect: good text, real citation, wrong for the person who asked. Example: a bank may close fraud cases up to ₹1 crore, an NBFC only up to ₹25 lakh.
- **How we found it:** we wrote test questions about these pairs. In the basic version the wrong rule was on top in 38.5% of them.
- **Fix:** first a label with the institution on each chunk. The wrong rule was never on top again, and it looked solved. Then we asked a better question: is **any** of the 5 chunks from the wrong rule? Still 84.6%. So we added a filter that leaves out a lookalike rule when the right version exists.
- **Result:** wrong rule in the top 5: from 84.6% to 0%. Recall: from 81.4% to 95.3% (43 questions).
- **Say it in 30 seconds:** "RBI publishes nearly the same rule for each type of institution, so my RAG found the right paragraph in the wrong document. Labels fixed the first result, but when I measured all five results, 85% of those questions still had a wrong rule in them. A small filter brought that to zero. The lesson was that my first metric hid the problem."

## Story 3: The rows that forgot their name

- **Problem:** the table about failed payments has group titles: ATM, IMPS, UPI. Under each are rows such as "account debited, beneficiary not credited, T + 1 day". Our reader kept the rows but not their group. A row about UPI no longer said "UPI" anywhere.
- **How we found it:** by reading the parsed text while writing test questions. No error, no failed test. The text only made no sense alone.
- **Fix:** each row now repeats its group and its column names, so it can be understood alone. A test checks that the UPI and IMPS rows name their payment system.
- **Result:** the example "My UPI transfer failed" finds the right row.
- **Say it in 30 seconds:** "In RAG, a chunk is read alone. My table rows had lost their group title, so a UPI rule did not contain the word UPI. Nothing crashed. I found it by reading my own data, and now every row carries its context."

## Story 4: The heading that leaked

- **Problem:** the paragraph about Small Accounts had the heading "Digital KYC Process", which belongs to the paragraph before it. Headings are part of the search label, so the label was wrong.
- **How we found it:** we printed paragraphs with their headings, and one pair did not fit together.
- **Cause:** on RBI pages a heading looks the same whether it starts a new section or sits inside a paragraph.
- **Fix:** wait and see what comes next. If a new numbered paragraph follows, the heading names a section. If plain text follows, it belongs to the current paragraph.
- **Say it in 30 seconds:** "The same HTML meant two different things. I could not decide when I saw the heading, only one step later. So the parser now holds the heading until it sees what follows."

## Story 5: Hybrid search made it worse

- **Problem:** common advice says to combine search by meaning with search by words. We did, and recall fell from 95.3% to 81.4%.
- **How we found it:** each change was measured alone.
- **Tried:** Postgres' ranking does not know that "bank" is common and "crypto" is rare. We wrote BM25, which does, in SQL. Recall rose to 90.7%. With a low weight, 94.2%. Still not better than without it.
- **Fix:** we left word search out. The code and the numbers stay in the repo.
- **The twist:** later we tested a much smaller embedding model for the public demo. There, the same word search **raised** recall from 77.9% to 86.0%.
- **Say it in 30 seconds:** "Everybody recommends hybrid search, so I built it, and with my embedding model it made results worse: 95 down to 91 percent, even with proper BM25. Then I tried a small embedding model, and there it helped a lot: 78 up to 86. So hybrid search repairs a weak embedding model and can disturb a strong one. I would never add it without measuring."

## Story 6: 100 percent was a warning

- **Problem:** after adding labels, the search got 100% on the first test questions.
- **What we did:** we did not celebrate. The questions used the same words as the rules. We added 18 questions the way people really talk: "The shop's card machine never printed a slip but my card was charged".
- **Result:** 95.3%, with two real misses that we can show and explain.
- **Also:** a check of the test questions found one that was wrong itself. We called it "unclear", but only one rule used the term, so it had a clear answer. We replaced it.
- **Say it in 30 seconds:** "When my search scored 100%, I took it as a sign that my test was too easy. I added questions in everyday language, and it dropped to 95%. Now the number means something."

## Story 7: The limit that could not work

- **Problem:** how does the system know that the rules do not contain the answer? The obvious way is to refuse when the best match is not similar enough.
- **How we found out:** we printed the best score for each question. An answerable one had 0.38. One without an answer had 0.78.
- **Fix:** no limit. The model reads the text and must choose ANSWER, ASK or NOT_FOUND. Code then checks what it wrote.
- **Say it in 30 seconds:** "I wanted to refuse below a similarity limit. Then I looked at the scores, and an unanswerable question scored twice as high as an answerable one. Similar topic does not mean it contains the answer."

## Story 8: The fix that passed its test and did not work

- **Problem:** each visitor may ask 10 questions a minute. The API recognised visitors by their network address. But behind the web page, every request comes from the web server, so all people together would have shared one limit.
- **First fix, wrong:** read the visitor's address from the `X-Forwarded-For` header. We believed that Next.js adds it. The unit test passed, because the test was built on the same belief.
- **How we found it:** a test with the real containers. We sent 11 questions, each with another made-up address. The last one had to be blocked. It was not.
- **Cause:** we looked at what really arrives. Next.js adds nothing. It only passes on what the visitor sent. So the limit could be avoided with one line in the request.
- **Fix:** a setting that says how many servers in front really add the address. It is 0 on our own computer, so the header is ignored. On a public host it is 1, and only the last address counts, because the host's own server wrote it.
- **Result:** through the real containers, question 11 is blocked in both cases, and a second visitor can still ask.
- **Say it in 30 seconds:** "I fixed a rate limit, my unit test was green, and it was still wrong. The test checked my assumption about the framework, not the framework. Only a test through the real containers showed that anyone could get around it with a fake header. Since then I test security limits from the outside, as an attacker would."

## Story 9: The reranker we did not add

- **Problem:** most RAG guides end with "add a reranker". The plan had one too. Its download was slow, so we had time to ask: how much could it win?
- **What we did:** a reranker only changes the order of what was found. So we measured recall with 5 and with 10 chunks: 95.3% and 97.7%. From those 10, even a perfect reranker can win one question of 43.
- **Fix:** no reranker. One model less to run and explain.
- **Say it in 30 seconds:** "Before adding a reranker I measured its best possible result. It could only gain two points, so I skipped it. Measuring the upper limit first is cheaper than building."

## Story 10: Right answers in the bin

- **Problem:** the first time the real model (Qwen 3.5 9B) ran, the app rejected 3 of its first 4 answers: "the model did not follow the format".
- **How we found it:** we printed the raw text of the model for 12 questions. The answers were fine. It wrote `ANSWER - The bank must...` on one line. Our code only accepted the word `ANSWER` alone on the first line.
- **Cause:** our own prompt. It explains the words as `ANSWER - the sources answer the question`, and the model copied the dash. The pretend model in our tests always wrote the perfect format, because we wrote it.
- **Fix:** the code now accepts the word with a line break, a dash or a colon after it. We did not make the prompt stricter: a small difference in form is easy for code and hard for a small model. The real Qwen format is now a test.
- **Result:** the same questions pass, with checked citations.
- **Say it in 30 seconds:** "With my mock model everything worked. With the real one, three of four answers were thrown away. The model was right, my parser was too strict, and my own prompt had taught it the format I rejected. A mock only behaves the way you imagine. Now I look at raw model output before I blame the model."

## Story 11: One prompt, two directions

- **Problem:** Qwen asked back when it should refuse. For "How much tax is deducted on fixed deposit interest?" it offered to talk about credit cards. It refused correctly in only 40% of the cases.
- **Fix:** the prompt now says exactly when to refuse, answer or ask back. Qwen's correct refusals went from 40% to 80%.
- **The catch:** we had changed the prompt after reading Qwen's mistakes, so a comparison with Gemma would favour Qwen. We ran Gemma with both prompts.
- **Result:** the same change pushed the models in opposite directions. Qwen became more careful. Gemma had been too careful, and its correct answers rose from 71.8% to 87.2%. With the first prompt Qwen looks better, with the final one Gemma has two more correct answers of 39, which is too close to call.
- **Say it in 30 seconds:** "I improved the prompt by looking at one model's errors, and then noticed that this makes the comparison unfair. So I ran both models with both prompts. The ranking changed with the prompt. A model comparison is really a comparison of model plus prompt, and with 39 questions a gap of two is noise."

## Story 12: The clock that counted twice

- **Problem:** the report said a typical answer takes 12.7 seconds. On the page we had just seen about 7.
- **How we found it:** two numbers for the same thing did not agree, so we looked at each step before trying to make anything faster.
- **Cause:** "time to write" starts after the search, so it already contains "time to first word". The report added both.
- **Fix:** count it once, with a test. The real number was 7.6 seconds.
- **Say it in 30 seconds:** "My report said 12.7 seconds, my eyes said 7. Before optimising I checked the measurement, and one step was counted twice. Check the clock before you make the code faster."
