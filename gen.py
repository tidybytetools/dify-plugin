import yaml, textwrap
from pathlib import Path
COST={"name":"max_cost_usd","type":"number","required":False,"default":0.5,"form":"form",
 "label":{"en_US":"Max cost per call (USD)","zh_Hans":"每次调用最高费用（美元）","pt_BR":"Custo máximo por chamada (USD)","ja_JP":"1回あたりの上限費用（USD）"},
 "human_description":{"en_US":"Hard spending cap for this run on your Apify account (0.01 to 5).","zh_Hans":"本次运行在您 Apify 账户上的费用上限（0.01–5）。","pt_BR":"Limite de gasto desta execução na sua conta Apify (0,01 a 5).","ja_JP":"このApify実行の上限費用（0.01〜5）。"}}
def P(name,typ,req,en,zh,pt,ja,llm,form="llm",default=None):
    d={"name":name,"type":typ,"required":req,"form":form,"label":{"en_US":en[0],"zh_Hans":zh[0],"pt_BR":pt[0],"ja_JP":ja[0]},
       "human_description":{"en_US":en[1],"zh_Hans":zh[1],"pt_BR":pt[1],"ja_JP":ja[1]},"llm_description":llm}
    if default is not None: d["default"]=default
    return d
TOOLS=[
 dict(name="verify_emails",actor="email-verifier",price="$0.002 per unique email",
  label=("Verify emails","验证邮箱","Verificar e-mails","メールを検証"),
  human=("Check a list of emails: syntax, MX records, disposable, role and typo (gmial.com). No SMTP pings.","检查邮箱列表：语法、MX 记录、一次性邮箱、角色邮箱和拼写错误。不做 SMTP 探测。","Verifica uma lista de e-mails: sintaxe, MX, descartáveis, de função e erros de digitação. Sem SMTP.","メールリストを検証：構文、MX、使い捨て、ロール、タイプミス。SMTP接続はしません。"),
  llm="Verify up to 1000 email addresses. Returns status valid/risky/invalid/unknown with a reason and didYouMean typo fixes. Does not send email.",
  params=[P("emails","string",True,("Emails","Emails one per line"),("邮箱","每行一个邮箱"),("E-mails","Um por linha"),("メール","1行に1件"),"Email addresses, one per line or comma separated. Max 1000.")],
  build='''emails = clean_text(p.get("emails"), "emails")
        lines = [e.strip() for e in emails.replace(",", "\\n").splitlines() if e.strip()]
        if len(lines) > 1000:
            raise ToolInputError("At most 1000 emails per call.")
        return {"emailsText": "\\n".join(lines), "checkDns": True}'''),
 dict(name="pdf_tables",actor="pdf-table-pull",price="$0.003 per page with a table, $0.01 per OCR page",
  label=("PDF tables to rows","PDF 表格提取","Tabelas de PDF","PDFの表を抽出"),
  human=("Pull the tables out of PDFs by link. Scanned PDFs work (OCR). Tables split across pages are joined.","通过链接从 PDF 中提取表格，支持扫描件（OCR），跨页表格自动合并。","Extrai tabelas de PDFs por link. PDFs escaneados funcionam (OCR).","リンクのPDFから表を抽出。スキャンPDF(OCR)対応、ページをまたぐ表も結合。"),
  llm="Extract tables from PDF files given as public https links. Returns table rows. Optional page range like 1-3.",
  params=[P("pdf_urls","string",True,("PDF links","One https link per line, max 20"),("PDF 链接","每行一个 https 链接，最多 20 个"),("Links de PDF","Um link https por linha"),("PDFリンク","1行に1つのhttpsリンク"),"Public https links to PDF files, one per line."),
          P("pages","string",False,("Pages","Optional, like 1-3,5"),("页码","可选，如 1-3,5"),("Páginas","Opcional, ex. 1-3,5"),("ページ","任意、例 1-3,5"),"Optional page range like 1-3,5.")],
  build='''inp = {"pdfUrls": [{"url": u} for u in clean_urls(p.get("pdf_urls"), "pdf_urls")]}
        pages = str(p.get("pages") or "").strip()
        if pages:
            if len(pages) > 50 or not all(c in "0123456789-, " for c in pages):
                raise ToolInputError("pages must look like 1-3,5")
            inp["pages"] = pages
        return inp'''),
 dict(name="doc_to_markdown",actor="doc-to-markdown",price="$0.003 per document (+$0.0003 per extra page)",
  label=("Document to Markdown","文档转 Markdown","Documento para Markdown","文書をMarkdownに"),
  human=("Turn PDF, Word or web pages (by link) into clean Markdown with tables kept.","将 PDF、Word 或网页（链接）转换为干净的 Markdown，保留表格。","Converte PDF, Word ou páginas web (por link) em Markdown limpo.","PDF・Word・Webページ(リンク)を表を保ったままMarkdownに変換。"),
  llm="Convert documents at public https links (PDF, DOCX, HTML) into Markdown. Returns one item per document with the Markdown text.",
  params=[P("file_urls","string",True,("File links","One https link per line, max 20"),("文件链接","每行一个 https 链接"),("Links","Um link https por linha"),("ファイルリンク","1行に1つのhttpsリンク"),"Public https links to PDF, DOCX or HTML files, one per line.")],
  build='''return {"fileUrls": [{"url": u} for u in clean_urls(p.get("file_urls"), "file_urls")], "outputMode": "documents"}'''),
 dict(name="chunk_markdown",actor="markdown-rag-chunker",price="$0.0001 per chunk",
  label=("Chunk Markdown for RAG","切分 Markdown（RAG）","Dividir Markdown para RAG","RAG用にMarkdownを分割"),
  human=("Split Markdown into heading-aware chunks with the heading path on each chunk.","按标题切分 Markdown，每个分块带标题路径。","Divide Markdown por títulos, cada chunk com o caminho de títulos.","見出し単位でMarkdownを分割し、各チャンクに見出しパスを付与。"),
  llm="Split Markdown text into chunks by heading for retrieval (RAG). Each chunk has text and heading_path.",
  params=[P("markdown","string",True,("Markdown","Markdown text"),("Markdown","Markdown 文本"),("Markdown","Texto Markdown"),("Markdown","Markdownテキスト"),"The Markdown text to split."),
          P("max_chars","number",False,("Max characters per chunk","Default 1500"),("每块最大字符数","默认 1500"),("Máx. caracteres","Padrão 1500"),("最大文字数","既定 1500"),"Maximum characters per chunk, 200 to 8000.",default=1500)],
  build='''try:
            mc = int(p.get("max_chars") or 1500)
        except (TypeError, ValueError):
            mc = 1500
        return {"markdownText": clean_text(p.get("markdown"), "markdown"), "maxChars": max(200, min(mc, 8000))}'''),
 dict(name="repair_json",actor="json-repair",price="$0.001 per document",
  label=("Repair JSON","修复 JSON","Consertar JSON","JSONを修復"),
  human=("Fix broken JSON from LLMs: single quotes, trailing commas, missing brackets, code fences.","修复 LLM 生成的损坏 JSON：单引号、尾逗号、缺失括号、代码块。","Conserta JSON quebrado de LLMs: aspas simples, vírgulas sobrando, colchetes faltando.","LLMが出した壊れたJSONを修復：シングルクォート、末尾カンマ、括弧不足など。"),
  llm="Repair malformed JSON text (for example from an LLM) and return valid JSON.",
  params=[P("json_text","string",True,("Broken JSON","The JSON text to fix"),("损坏的 JSON","要修复的 JSON 文本"),("JSON quebrado","Texto JSON a consertar"),("壊れたJSON","修復するJSONテキスト"),"The malformed JSON text.")],
  build='''return {"jsonText": clean_text(p.get("json_text"), "json_text")}'''),
]
tool_files=[]
for t in TOOLS:
    y={"identity":{"name":t["name"],"author":"tidybytetools","label":dict(zip(["en_US","zh_Hans","pt_BR","ja_JP"],t["label"]))},
       "description":{"human":{k:v+f" Paid: {t['price']} on your Apify account." if k=="en_US" else v for k,v in zip(["en_US","zh_Hans","pt_BR","ja_JP"],t["human"])},"llm":t["llm"]},
       "parameters":t["params"]+[COST],
       "extra":{"python":{"source":f"tools/{t['name']}.py"}}}
    Path(f"tools/{t['name']}.yaml").write_text(yaml.safe_dump(y,allow_unicode=True,sort_keys=False))
    tool_files.append(f"tools/{t['name']}.yaml")
    cls="".join(w.title() for w in t["name"].split("_"))+"Tool"
    Path(f"tools/{t['name']}.py").write_text(f'''from __future__ import annotations

import json
from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from apify_client_lite import ToolInputError, clamp_cost, clean_text, clean_urls, run_actor  # noqa: F401

ACTOR = "{t['actor']}"


def build_input(p: dict[str, Any]) -> dict[str, Any]:
        {t['build']}


class {cls}(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        token = (self.runtime.credentials or {{}}).get("apify_api_token")
        try:
            items = run_actor(token, ACTOR, build_input(tool_parameters), clamp_cost(tool_parameters.get("max_cost_usd")))
        except ToolInputError as exc:
            yield self.create_text_message(f"Error: {{exc}}")
            return
        yield self.create_json_message({{"count": len(items), "items": items}})
        yield self.create_text_message(json.dumps(items, ensure_ascii=False)[:20000])
''')
prov={"identity":{"author":"tidybytetools","name":"tidybytetools","label":{"en_US":"Tidy Byte Tools","zh_Hans":"Tidy Byte Tools","pt_BR":"Tidy Byte Tools","ja_JP":"Tidy Byte Tools"},
  "description":{"en_US":"Paid data cleanup Actors on Apify. Uses your own Apify token; runs are billed to your Apify account with a cost cap on every call.","zh_Hans":"Apify 上的付费数据清理 Actors。使用您自己的 Apify 令牌，费用记在您的账户上，每次调用都有费用上限。","pt_BR":"Actors pagos de limpeza de dados na Apify. Usa o seu próprio token; cada chamada tem limite de custo.","ja_JP":"Apify上の有料データ整理Actor。ご自身のApifyトークンを使い、各呼び出しに上限費用があります。"},
  "icon":"icon.png","tags":["productivity","utilities"]},
 "credentials_for_provider":{"apify_api_token":{"type":"secret-input","required":True,
  "label":{"en_US":"Apify API token","zh_Hans":"Apify API 令牌","pt_BR":"Token da API Apify","ja_JP":"Apify APIトークン"},
  "placeholder":{"en_US":"Paste your own Apify API token"},
  "help":{"en_US":"Create one in Apify Console > Settings > API & Integrations. Apify's free plan includes monthly usage credit. The plugin never uses a shared token.","zh_Hans":"在 Apify 控制台 Settings > API & Integrations 创建。Apify 免费套餐每月包含使用额度。","pt_BR":"Crie em Apify Console > Settings > API & Integrations. O plano grátis da Apify inclui crédito mensal.","ja_JP":"Apify Console > Settings > API & Integrations で作成。Apifyの無料プランには毎月の利用クレジットがあります。"},
  "url":"https://console.apify.com/settings/integrations"}},
 "tools":tool_files,"extra":{"python":{"source":"provider/tidybytetools.py"}}}
Path("provider/tidybytetools.yaml").write_text(yaml.safe_dump(prov,allow_unicode=True,sort_keys=False))
