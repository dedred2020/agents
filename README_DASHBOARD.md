# CRM Terminal Dashboard

Single-file HTML CRM dashboard. Reads a local `.xlsx` file via SheetJS.

1. Place your Excel file in this directory and name it `crm.xlsx` (or edit `CONFIG.XLSX_URL` at the top of the `<script>` block in `index.html`).
2. From this directory, run: `python3 -m http.server 8000`
3. Open `http://localhost:8000` in your browser, then use the **↻ RELOAD** button to re-read the file after edits.
4. Expects two sheets: an **Active Orders** sheet (with month columns Jan–Dec and holiday columns) and a **Log** sheet (with cost / shipping / company / industry / email / phone / date columns). Sheet- and column-name lookups are tolerant of common variations.
