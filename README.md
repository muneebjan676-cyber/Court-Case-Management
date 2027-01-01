# د افغانستان د محکمې د دوسیو مدیریت

د محکمې لپاره د Python، PySide6 او SQLite پر بنسټ د آفلاين ډیسکتاپ اپلیکیشن پروژه.

> **د کار حالت:** د دوسیو د ثبت/سمون فورمه، د اشخاصو، جلساتو، اجراآتو او اسنادو د ثبت/سمون پاڼې، د کټګوریو مدیریت، راپورونه، د بیک‌اپ او Restore کنټرولونه او د Windows بسته جوړولو سکریپټ ورزیات شوي دي. د بشپړ قضایي بهیر، د کاروونکو د رولونو، د اسنادو د فایلونو د خوندي محلي ساتنې، د پراخو UI ازموینو او د حقیقي Windows کمپیوټر د منلو ازموینه لا لازمه ده. تر دغو ازموینو مخکې پروژه د رسمي قضایي تولیدي استعمال لپاره تصدیق شوې نه ده.

## مهمې ځانګړتیاوې

- آفلاين SQLite ډیټابیس؛ معلومات په محلي کمپیوټر کې ساتل کېږي.
- د لومړي ځل پرانیستلو پر مهال د امنیتي رمز جوړول او د راتلونکو ننوتنو تصدیق.
- د رمزونو PBKDF2-HMAC-SHA256 هش کول.
- د قضیو، اشخاصو، دعوو، جلساتو، اجراآتو، اسنادو، یادښتونو، دندو، یادوونکو او نورو لپاره ډیټابیس ماډیولونه.
- د دوسیو اصلي کټګورۍ او د کاروونکي له خوا د فرعي کټګوریو جوړول او نوم بدلول.
- د حذف شوو ریکارډونو Recycle Bin.
- د SQLite بیک‌اپ او Restore ماډیولونه.
- د پښتو/دري RTL انټرفېس او د Arabic Typesetting د فونټ تنظیم.

## اړتیاوې

- Windows 10/11 (د هدف ډیسکتاپ چاپېریال)
- Python 3.11 یا 3.12
- د Arabic Typesetting فونټ په Windows کې نصب وي، څو د انټرفېس ټاکل شوی فونټ په سمه بڼه ښکاره شي.

## نصب او چلول

په پروژې فولډر کې:

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m app.main
```

که PowerShell د فعالولو اجازه نه ورکوي، دا مستقیم امرونه هم کار کوي:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m app.main
```

## محلي معلومات او امنیت

- اصلي SQLite فایل: `~/.court_case_management/court_cases.db`
- د ننوتلو رمز ډیټابیس: `~/.court_case_management/security.db`
- که د پخوانۍ نسخې `database/security.db` فایل موجود وي، د نوي مسیر ته د انتقال هڅه کېږي او موجود نوی فایل نه بدلوي.
- د ډیټابیسونو، بیک‌اپونو، secrets او محلي فایلونو د Git له لارې د ثبت مخنیوي لپاره `.gitignore` شته.
- د قضایي واقعي معلوماتو فایلونه، رمزونه او بیک‌اپونه GitHub ته مه پورته کوئ.
- یوازې د رمز لرل د ډیسک د کوډ کولو بدیل نه دی؛ د محرم قضایي معلوماتو لپاره د Windows د وسیلې کوډول، محدود کارن حسابونه او جلا خوندي بیک‌اپونه هم وکاروئ.

## ټېسټونه

```bash
python -m compileall -q app database security tests
python -m unittest discover -s tests -p "test_*.py" -t . -v
```

GitHub Actions د هر push او د `main` پر وړاندې د Pull Request پر مهال د Python فایلونو تالیف او ټول unit tests چلوي.

## د Windows executable جوړول

د Windows په PowerShell کې:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\\build_windows.ps1
```

د جوړ شوي پروګرام مسیر:

```text
dist\\CourtCaseManagement\\CourtCaseManagement.exe
```

GitHub Actions هم د ټولو ازموینو تر بریا وروسته د Windows پروګرام bundle جوړوي او د workflow artifact په توګه یې ساتي.

## د کټګوریو API

د کټګوریو او فرعي کټګوریو لپاره `database.categories` وکاروئ:

- `list_categories(parent_id=None)`
- `list_category_tree()`
- `create_category(name, parent_id=None, sort_order=0)`
- `rename_category(category_id, new_name)`
- `set_category_active(category_id, is_active)`

د فعالو فرعي کټګوریو یا له موجودو دوسیو سره تړلې کټګورۍ غیرفعالول منع دي. د دوسیې ثبت او اصلاح پر مهال هم د اصلي او فرعي کټګورۍ اړیکه تاییدېږي.

## د پراختیا راتلونکي کارونه

1. د اشخاصو، جلساتو، اجراآتو، اسنادو او راپورونو بشپړ Qt پاڼې.
2. د دوسیې د ثبت/سمون فورمه او د کټګوریو د مدیریت ګرافیکي صفحه.
3. د کاروونکو/رولونو د اجازو بشپړ اتصال له انټرفېس سره.
4. د بیک‌اپ/Restore د کاروونکي انټرفېس او د بیا رغونې تمرینونه.
5. د Windows لپاره د نصب وړ بسته، د فونټ شاملول/توزیع او د حقیقي Windows کمپیوټرونو ازموینه.
6. د محرمیت، د لاسرسي د اجازو، audit trail او د ډیټا د ساتنې خپلواکه امنیتي ارزونه.

## جواز او د قضایي معلوماتو یادونه

دا پروژه د پراختیا په حالت کې ده. تر رسمي حقوقي، امنیتي او عملیاتي ارزونې مخکې یې د واقعي قضایي معلوماتو د یوازینۍ ثبت سرچینې په توګه مه کاروئ.
