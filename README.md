# د افغانستان د محکمې د دوسیو مدیریت — Windows Desktop

دا پروژه د Python، PySide6 او SQLite پر بنسټ آفلاین Windows Desktop Application ده. د وېب‌سایټ یا آنلاین نسخې په توګه نه جوړېږي.

## د پروګرام پېژندنه

د اپلیکیشن نښان یوازې د عدالت تله ده؛ هېڅ انساني څېره یا مجسمه پکې نشته. د پرانیستلو پر پرده، د ننوتلو په کړکۍ او د اپلیکیشن په هویت کې «فريد احمد منيب» د Arabic Typesetting فونټ په کارولو ښودل کېږي. د مرکزي کړکۍ شالید کې د تلې او نوم کم‌رنګ واټرمارک هم شته.

د «زموږ په اړه» برخه کې د جوړوونکي پېژندنه، د لومړنۍ خپرونې د نیمګړتیاوو د اصلاح ژمنه او د کاروونکي له خوا غوښتل شوی درناوي متن ځای پر ځای شوی دی.

## مهمې ځانګړتیاوې

- آفلاين SQLite ډیټابیس؛ ټول معلومات په محلي کمپیوټر کې ساتل کېږي.
- د لومړي ځل لپاره د امنیتي رمز جوړول او د راتلونکو ننوتنو تصدیق.
- د دوسیو ثبت، سمون، لټون، کټګورۍ او فرعي کټګورۍ.
- د اشخاصو، مدعي، مدعي‌علیه، وکیل، استازي او شاهدانو اړیکې له دوسیو سره.
- د جلسو، حاضري او قضایي اجراآتو مدیریت.
- د دوسیو انتقال او د انتقال تاریخچه.
- د «خارج شوې دوسيې» د پایلو له مخې د دوسیې ختمول.
- د مالي دعوو، دندو او یادونو ثبت او تعقیب.
- د فعالیتونو Audit Log.
- د اسنادو ثبت او له دوسیو سره اړیکه.
- راپورونه، احصائیې، بیک‌اپ او Restore.
- پښتو/دري RTL او Arabic Typesetting فونټ.
- د عدالت تله د Windows EXE د Icon په توګه.

## Windows نسخه ترلاسه کول

د GitHub Actions له وروستي بریالي Windows build څخه CourtCaseManagement-Windows artifact ډاونلوډ کړئ. ZIP استخراج کړئ او CourtCaseManagement.exe وچلوئ. د EXE ترڅنګ _internal فولډر مه جلا کوئ؛ دواړه باید په خپل ځای پاتې وي.

## د پراختیا او ازموینې اړتیاوې

- Windows 10 یا Windows 11
- Python 3.11 یا 3.12 د پراختیا لپاره
- Arabic Typesetting فونټ په Windows کې نصب وي.

### له سرچینې څخه چلول

python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m app.main

### Windows executable جوړول

Set-ExecutionPolicy -Scope Process Bypass
.\build_windows.ps1

د جوړېدو مسیر: dist\CourtCaseManagement\CourtCaseManagement.exe

## د ډیټابیس او محرمیت معلومات

- اصلي SQLite ډیټابیس: %USERPROFILE%\.court_case_management\court_cases.db
- د ننوتلو امنیتي ډیټابیس: %USERPROFILE%\.court_case_management\security.db
- د قضایي معلوماتو فایلونه، رمزونه او بیک‌اپونه GitHub ته مه پورته کوئ.
- د پروګرام رمز د SQLite فایل encryption نه دی. د محرم قضایي معلوماتو لپاره BitLocker/Device Encryption، محدود Windows حسابونه او جلا خوندي بیک‌اپونه فعال وساتئ.
- د واقعي قضایي استعمال مخکې د محکمې پر خپل Windows کمپیوټر د منلو ازموینه، د معلوماتو د انتقال تمرین او خپلواکه امنیتي ارزونه ضروري ده.

## ازموینې

python -m compileall -q app database security tests
python -m unittest discover -s tests -p "test_*.py" -t . -v

GitHub Actions د Python 3.11 او 3.12 پر Windows او Ubuntu د ازموینو ترڅنګ د Windows executable بسته هم جوړوي.

## اوسنی محدودیت

د لومړي ځل رمز د پروګرام د ننوتلو دروازه ساتي، خو د څو کاروونکو د رولونو پر بنسټ د هرې پاڼې او هر عمل د اجازو بشپړ تطبیق لا د جلا امنیتي پړاو موضوع ده. تر دې بشپړېدو او د حقیقي محکموي چاپېریال تر ازموینې مخکې، پروګرام د محرم رسمي معلوماتو لپاره تصدیق شوی تولیدي سیستم نه ګڼل کېږي.
