# Time log

Hard cap: 3 hours wall clock, start to send pack.
Paused time (waiting on Vishnu, no work happening) is logged as a pause and not counted.

- Start: 2026-12-05 03:27 GMT
- 03:27 to 03:34 GMT: Phase 0 started (git init, modules copied from enterprise-rag-assistant). Session stopped. (7 min)
- 12:20 GMT: resumed Phase 0.
- 12:22 GMT: PAUSED. Blocked: no .env with an LLM key in this folder, and BRIEF.md needs the advert text. Used so far: 9 min.
- 12:35 GMT: resumed. Test call failed: API_KEY_INVALID. The .env holds pasted shell commands instead of the key (GOOGLE_API_KEY is set to a "cd ..." line).
- 12:38 GMT: PAUSED again, waiting on a valid key. Used so far: 12 min.
- 12:39 GMT: resumed. Test call OK on gemini-3.6-flash (11 prompt / 1 completion tokens).
- 12:40 GMT: Phase 0 done (BRIEF.md pending advert text). Phase 1 start.
- 12:46 GMT: BRIEF.md written from the CLAUDE.md scope (advert text unavailable, per Vishnu).
- 12:52 GMT: collector lost DNS mid-run (23 products saved). Restarted it, skipping pages already saved; trimmed later categories to keep near 120 products.
- 13:09 GMT: Phase 1 done. 102 products, 5 categories (collection overlapped with Phase 2 coding).
- 13:10 GMT: Phase 2 done (5 example questions run, 9 tests pass). Phase 3 start.
- 13:17 GMT: eval run 1 on gemini-3.6-flash stopped at item 15: free tier allows 20 requests/day for that model. Probed others: 3.8-flash and 3.5-flash-lite answer, 3.5-flash out of quota, 3.7-flash overloaded, 2.5-flash retired. Switched to gemini-3.5-flash-lite and restarted the eval from item 1 (partial run discarded, noted in RESULTS.md).
- 13:29 GMT: eval run 1 complete on gemini-3.5-flash-lite: 16/20 answerable, 10/10 traps.
- 13:31 GMT: fixed 2 failures (answer check joined 'part 98127000' into a fake code; model codes in descriptions such as Kappa UP200 were not searched). Re-running eval once.
- 13:32 GMT: Phase 3 done. RESULTS.md written. Phase 4 start.
- 13:34 GMT: Streamlit app checked in the browser (chat answer with citation, hand-off, team inbox). README filled. Running code review.
- 13:35 GMT: code review done; fixed 8 findings (grounding checks, unknown-code hand-off in all modes, crash on odd JSON, inbox shows plain text). 12 tests pass. Confirmation eval run 3 on the reviewed code.
- 13:39 GMT: Phase 4 done apart from the push (waiting on Vishnu's yes to create the public GitHub repo). Phase 5: SEND.md drafted.
- 13:40 GMT: PAUSED, waiting on the push decision. Used so far: 7 + 2 + 65 = 74 min (1 h 14 min). The push and the final SEND.md link will be added to this total.
- 15:08 GMT: resumed after Vishnu's go-ahead. Created public repo github.com/vishnu0529/venezia-spare-parts-assistant and pushed. SEND.md link and time filled.
- 15:10 GMT: STOP. Phase 5 done.

**Total: 76 min (1 h 16 min) of the 3 h cap.** Made up of 7 min (03:27 to 03:34) + 2 min (12:20 to 12:22) + 65 min (12:35 to 13:40) + 2 min (15:08 to 15:10). Pauses while waiting on Vishnu (key, push decision) are not counted.
- 19:44 GMT: resumed for a frontend polish pass (Vishnu asked for a professional UI). Clock running again.
- 19:52 GMT: STOP. Frontend pass done: redesigned app (header, example questions, part cards, clarify flow, filterable team inbox, catalogue tab), checked in the browser, screenshots in README. (8 min)

**Revised total: 84 min (1 h 24 min) of the 3 h cap.** 76 min for the build plus 8 min for the frontend pass (19:44 to 19:52).
- 19:12 GMT: hosting only, after the build. Vishnu deployed the app on Streamlit Community Cloud. Added a first-start index build to app.py (qdrant_data/ is not in the repo, so the hosted copy had an empty index) and put the live link in README and SEND.md. Not counted in the build total above.
- 14:29 GMT 7 Dec: hosting fix only (not counted): hosted demo got Gemini 503 overloaded; added fallback to a second model on 503/429.
