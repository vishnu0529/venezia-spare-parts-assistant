# Send pack (draft, not sent)

Channel: Indeed message to Ross. Vishnu sends it; nothing has been sent.

---

Hi Ross,

As promised, here is the AI challenge: a spare-parts assistant.

It answers customer questions only from a product list, finds parts by part number or by description, cites the product behind every answer, and passes anything it is unsure of (or anything about orders, refunds, stock or fitting) to your team instead of guessing.

Try it (no install): https://venezia-spare-parts-assistant-imtzgvygs8wtqpfha6y6rb.streamlit.app/
Repo: https://github.com/vishnu0529/venezia-spare-parts-assistant
Run it yourself: install the requirements, add a Gemini key, then `python -m assistant.ingest` and `streamlit run app.py`.

I tested it on 30 questions written before the first run: 18/20 answered with the right part cited on the final run (16 and 17 on earlier runs), and 10/10 trick questions handed to a person every time. It uses a 102-product public sample of your site, not live with customers.

Time taken: 1 hour 24 minutes.

Happy to run it on your real product list whenever suits.

Vishnu
