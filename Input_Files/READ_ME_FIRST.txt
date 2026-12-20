Input_Files - the files assistant_5.py can read
=============================================

Put the files you want to ask questions about in this folder (sub-folders are fine).
Then, in assistant_5.py, type /files to see them, or just ask, e.g.
  "What is the total in invoice_march.pdf?"
  "Summarise the meeting notes."
  "What does the photo receipt.jpg say?"

Readable kinds: PDF, Word (.docx), Excel (.xlsx .xlsm .xls), CSV/TSV, PowerPoint (.pptx),
OpenDocument (.odt .ods .odp), RTF, EPUB, e-mails (.eml), HTML, text/Markdown/log files,
JSON/XML/YAML and other data files, Jupyter notebooks, source code, and images
(PNG, JPEG, HEIC, WebP, TIFF, GIF, BMP, camera RAW, SVG and many more).

Not readable: old .doc/.ppt (save them as .docx/.pptx), archives (unzip them here first),
password-protected Office files.

Privacy: files are read on this computer. Their text is sent only to the AI model set in
.env (a local Ollama model by default). Nothing in this folder is changed or deleted.
This guide file itself is never read as a document.
