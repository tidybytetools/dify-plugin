# Tidy Byte Tools for Dify

**Author:** tidybytetools · **Version:** 0.0.1 · **Type:** Tool · **Source:** https://github.com/tidybytetools/dify-plugin · **Contact:** support@tidybytetools.com

Five data cleanup tools for Dify apps and agents:

| Tool | What it does | Price on your Apify account |
|---|---|---|
| Verify emails | Syntax, MX records, disposable, role and typo check (gmial.com → gmail.com). No SMTP pings. | $0.002 per unique email |
| PDF tables to rows | Pulls tables out of PDFs by link. Scanned PDFs (OCR) and tables split across pages. | $0.003 per page with a table, $0.01 per OCR page |
| Document to Markdown | PDF, Word or web page links to clean Markdown, tables kept. | $0.003 per document, +$0.0003 per extra page, $0.005 per OCR page |
| Chunk Markdown for RAG | Heading-aware chunks, each with its heading path. | $0.0001 per chunk |
| Repair JSON | Fixes broken JSON from LLMs. | $0.001 per document |

Each run also has an Apify start fee of $0.00005.

## This plugin uses a paid service
Every tool runs a **paid** Tidy Byte Tools Actor on [Apify](https://apify.com/tidybytetools) with **your own Apify API token**. Charges go to your Apify account. You set a **max cost per call** (default $0.50, max $5); Apify stops the run at that cap.

**Free options:**
- Apify's free plan includes monthly usage credit, which covers small tests.
- Free, open-source versions that run on your own computer: [doc2md-lite](https://pypi.org/project/doc2md-lite/), [pdf-table-pull-lite](https://pypi.org/project/pdf-table-pull-lite/), [md-chunk-lite](https://pypi.org/project/md-chunk-lite/), [json-repair-lite](https://pypi.org/project/json-repair-lite/) (MIT).

## Setup
1. Create an Apify account and copy your API token from **Apify Console > Settings > API & Integrations**.
2. Install this plugin in Dify and paste the token into the plugin credentials. The plugin checks it with `GET /v2/users/me`.
3. Add any of the 5 tools to a workflow or agent.

## Usage examples
- Agent: "Check these leads and tell me which emails are risky: ana@gmial.com, info@mailinator.com" → `verify_emails`.
- Workflow: a PDF link from a form → `pdf_tables` → a Code node that writes rows to a sheet.
- Knowledge prep: `doc_to_markdown` → `chunk_markdown` → your vector store.

## Limits and safety
- Only our own 5 Actors can be called. No arbitrary Actors, no code execution.
- Inputs are checked first: up to 1,000 emails, 20 links (http/https only) and 200,000 characters per call.
- Each call waits up to 120 seconds, retries once on Apify rate limits or server errors, and never puts your token in an error message.
- Network access: `api.apify.com` only. The Actors themselves download the file links you give them.

## Privacy
See [PRIVACY.md](PRIVACY.md). The plugin stores and logs nothing; data goes to your own Apify account.

## Support
Open an issue at https://github.com/tidybytetools/dify-plugin/issues or email support@tidybytetools.com.
