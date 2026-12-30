# DataClean AI | Windows par shuru karo

1. ZIP par right-click → Extract All. D drive mein extracted folder kholo. ZIP ke andar se app mat chalao.
2. PowerShell mein `py -3 --version` ya `python --version` dekho. Python 3.10+ chahiye. Agar missing hai toh https://www.python.org/downloads/windows/ se Python 3.12 install karo. Add Python to PATH select karo.
3. Internet on rakho aur START.cmd double-click karo. Pehli baar packages install honge. Baad mein offline chal sakta hai. PowerShell se run karne ke liye isi folder mein `.\START.cmd` likho.
4. Terminal khula rehne do. Browser nahi khula toh terminal ka http://127.0.0.1 wala poora link copy karo, port bhi.
5. Sample par Before aur After dekho. Rows 12 se 10 hongi. Score 77.8 se 92 hoga. Missing cells 4 rahenge.
6. Missing values → Fill with a value select karo. Sample mein Unknown lagega. Real data mein amount ko Unknown likhne se numeric analysis affect ho sakta hai. Pehle Keep empty try karo.
7. Import file se samples/orders.xlsx try karo. Phir apni file ki copy use karo. Excel worksheet dropdown se sheet select karo. Ek baar mein ek sheet clean hogi; sheet badalne par rules, checkpoints aur confirmations reset honge. Export sirf selected sheet ka hoga. Formula ho toh Excel mein Paste Special → Values se copy banao. Multiple files ke liye Import files mein Ctrl daba kar 2–5 CSV/XLSX select karo (total 5 MiB). Sab files mein column names same hone chahiye. Batch mein har XLSX ki first worksheet use hoti hai. Consolidated sources card mein file order aur record ranges check karo; Source manifest CSV bhi download kar sakte ho. Duplicate cleaning poore combined dataset par chalegi.
8. CSV, Excel ya PDF report button dabao. Browser ke downloads mein result check karo. Close karne ke liye terminal mein Ctrl+C dabao.
9. Tests ke liye setup ke baad PowerShell mein `.\.venv\Scripts\python.exe -m unittest -v` chalao.

## VS Code / PowerShell se manual setup (optional)

Agar double-click launcher ki jagah terminal se setup karna hai, pehle official [GitHub release](https://github.com/amit-singh-ds/DataClean-AI/releases/latest) se source lo aur files inspect karo. VS Code mein **File → Open Folder** se woh extracted folder select karo jisme `app.py` aur `requirements.txt` hain. Menu se **Terminal → New Terminal** kholo. PowerShell mein yeh commands ek-ek karke run karo:

```powershell
Get-Location
Get-Content .\requirements.txt
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe app.py
```

Python 3.12 recommended hai; maintainer ne Python 3.14.3 par bhi v0.17.1 ka setup aur automated tests successful run kiye hain. Agar Python launcher nahi hai, installed Python 3.10+ verify karne ke baad `python` use kar sakte ho instead of `py -3`. First installation ke liye internet chahiye. Baad mein app start karne ke liye sirf last command chalao; virtual environment activation ki zarurat nahi. Terminal khula rakho aur printed local browser address kholo. Stop karne ke liye Ctrl+C dabao.

**Windows security warning:** agar Smart App Control, antivirus ya organization ki application-control policy koi file block kare, protection ko off mat karo, blocked file ko unblock mat karo aur warning ko bypass mat karo. Official source aur file integrity check karo, security software se scan karo aur managed computer par administrator se approval lo. Upar ka normal development setup sirf trusted source aur permitted environment ke liye hai; agar Python ya project blocked hai to stop karo. Bina installation ke synthetic [browser demo](https://amit-singh-ds.github.io/DataClean-AI/) try kar sakte ho. See [Microsoft's Smart App Control guidance](https://support.microsoft.com/en-us/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions).

## 4 GB laptop performance check (optional)

Pehle START.cmd se setup complete karo aur app ko Ctrl+C se band karo. Isi folder mein `BENCHMARK.cmd` double-click karo, ya PowerShell mein `.\BENCHMARK.cmd` chalao. Yeh 20,000 synthetic rows (200,000 cells) par analysis, CSV aur Excel export ka time aur benchmark Python process ki maximum resident RAM (MiB) dikhata hai. Internet, personal file aur paid API ki zarurat nahi.

Output mein `process_memory.peak_resident_mib` dekho. Windows ka peak working set process shuru hone se count hota hai, sirf cleaning ka extra RAM nahi. Browser aur baaki apps ka memory ismein include nahi hai. Agar counter unavailable hai, null dikhega. Real Windows laptop par Task Manager mein system RAM bhi dekho. GitHub feedback mein sirf benchmark results, approximate RAM aur OS share karo; personal data nahi.

## Agar dikkat aaye

- Table text limit aaye toh file split karo ya long-text column mein Most frequent ki jagah Keep empty select karo. Import/cleaning mein 8 Mi characters, header mein 256 characters aur CSV download mein 64 MiB ki safety limit hai. Koi value silently cut nahi hoti.

- pip error aaye toh internet aur Python version check karke START.cmd phir chalao.
- Python badla hai toh app band karo aur project ke andar .venv folder ko .venv-old rename karke phir start karo.
- CSV error mein Excel se CSV UTF-8 (comma delimited) save karo. Har column ka unique naam rakho.
- GitHub par sirf source files aur synthetic samples daalo. .venv, personal datasets aur client reports upload mat karo.


## v0.4.0 ka sample test

Import file mein samples folder se audit.csv kholo. Left side mein Column studio click karo. Amount select karke Missing cells mein Median lagao. Preview mein order 004 ka amount 130 hoga. 9000 outlier hai aur data mein rahega. Date par Day first aur City par Most frequent try karo. Excel totals ke liye sidebar mein Numeric column se Amount select karo. Undo aur Redo upar hain.

## v0.5.0 ka demo

Left menu mein ML insights → Try ML demo click karo. Sample change karne se current rules reset honge. Row 32 mein 8400 review ke liye dikhega. Smart Clean lagane par blank Amount mein 1069 aayega. 8400 ko app delete nahi karega. Undo se pichhli setting wapas aayegi.

## v0.6.0 mein cleaning rules save karo

Sample file par rules set karo. Sidebar se Save rules dabao. JSON file download hogi. Agle mahine same column names aur order wali CSV/XLSX import karo, Load rules dabao aur saved JSON select karo. Data dobara calculate hoga. Preview check karo, zarurat ho toh Undo dabao. JSON mein original rows nahi hain, par column names aur replacement text hote hain.

## v0.7.0 mein poori file review karo

Data preview mein Before/After choose karo. Search rows mein naam ya number type karo, Apply dabao. Search column se ek column choose kar sakte ho. Show rows mein missing, duplicate group ya invalid format filter lagao. Previous/Next se har 50 rows ka page dekho. Column studio mein Number · decimal check se mixed numeric column ki galat values flag kar sakte ho. Preview filters export ko change nahi karte.

## Data profiling (v0.8.0)

Sidebar mein **Data profiling** open karo. Before/After se column-wise missing, distinct aur completeness compare karo. Column name select karke common values aur review recommendations dekho. Recommendation automatic data change nahi karti. **Review in Column studio** se rule choose karo aur Undo se revert kar sakte ho.

## Review status (v0.9.0)

Data preview → After mein **Review status** dekho. Filled cells highlighted hain aur Source number se imported record identify kar sakte ho. Filled ka matlab original source se verified nahi hai. **Show review rows** se blank ya filled cells wale records dekho. **Review audit CSV** download karne par sab affected retained cells ki list milti hai. Original file change nahi hoti. Actual sales revenue ke liye estimated amount ko source se verify karo.

## Source checks (v0.10.0)

Data preview → After → Show review rows. Filled cell ka original record check karo, phir Confirm source dabao agar value match karti hai. Undo check se confirmation hata sakte ho. Numeric column select karo, total mein observed aur user-checked numbers hi include honge; unchecked estimate, blanks aur invalid numbers exclude honge. Review-cleared CSV mein sirf woh rows aayengi jinmein blank ya unchecked replacement nahi hai. Normal CSV/Excel exports unchanged hain. App khud original documents verify nahi karti. Page reload ya new import se checks clear honge; pehle audit CSV download karo.

## Safer export (v0.10.1)

Numeric column mein sirf supported plain decimals Excel numbers banenge. Invalid ya zyada precision wali replacement values text rahengi; blank amount empty rahega. Excel totals mein text count nahi hota, isliye report aur original source se result check karo. CSV mein formula-jaisi values ko guard kiya jata hai; literal text preserve karne ke liye XLSX prefer karo.

## Audit reports (v0.15.0)

Open Audit reports to download the cleaning audit and before/after quality issues CSV. The files identify imported records and affected columns, not raw cell values. Keep the files private; they describe the currently selected rules, not a permanent history. Empty reports still include headers.

## Advanced validation (v0.14.0)

In Column studio, select Business validation, choose inclusive numeric range or exact permitted values (one per line), then Apply constraint. Review failed values before export. Constraints flag only; blanks are separate. Use None and Apply to remove a constraint. Recipes and workflows preserve these settings; keep permitted values private if sensitive.

samples/quality-keys.csv import karo. Column studio → Order ID → Require unique nonblank values enable karo. Review repeated keys click karne se O-003 ke dono records dikhenge. Customer ID repeat hona transaction data mein normal ho sakta hai. Quantity par Integer ya Nonnegative decimal check try karo, Active par Boolean. Data profiling aur PDF report mein rule score aur flags dekho. Checks rows delete nahi karte aur source accuracy prove nahi karte.

For composite identifiers, select 2–5 columns under Composite keys and apply the rule. Review repeated combinations before deciding whether records are genuinely duplicate. This check never deletes rows.

Use Workflows to save named cleaning-rule checkpoints. Download the JSON before exiting, then import it after loading a dataset with matching columns; Restore applies the chosen checkpoint. No dataset rows or source checks are saved in the workflow file.


### Badi CSV file (experimental)

Dashboard ka 5 MiB limit change nahi hua. Badi CSV ke liye **LARGE-CSV.cmd** double-click karo. CSV ka full path paste karo, output filename select karo aur missing-value strategy choose karo. Ek CSV (100 MiB, 250,000 rows, 5,000,000 cells tak, whichever first) row-by-row process hogi. Output CSV aur JSON summary milegi. Existing file overwrite nahi hogi. Temporary deduplication index ke liye output folder mein free disk space chahiye. Is mode mein dashboard, ML, PDF, Excel, multi-file consolidation aur full audit nahi hain.
