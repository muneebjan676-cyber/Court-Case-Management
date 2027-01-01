# د محکمې د دوسیو مدیریت — Desktop v2

نوې Windows Desktop پروژه: Electron + React + SQLite، د بشپړ آفلاین کار لپاره.

## پراختیا
Windows 10/11 او Node.js LTS ته اړتیا ده.

```powershell
cd desktop-v2
npm install
npm run dev:app
```

## Installer او Portable EXE
```powershell
cd desktop-v2
npm install
npm run dist
```
خروجی په `release\\` کې جوړېږي.

## محلي ډاټا
SQLite او ضمیمې به په `%APPDATA%\\CourtCaseManagement\\` کې وساتل شي. د تولیدي نسخې تر مخه د ټولو ۱۴ ماډیولونو CRUD، د هجري شمسي نېټو تصدیق، د Backup/Restore بشپړتیا او د شبکې صفر غوښتنې باید عملي وازمویل شي.

یادونه: د ۱۶ سکرین‌شاټونو اصلي فایلونه په دې کار کې ضمیمه نه دي؛ د Base44 موجود اپلېکېشن او ورکړل شوی تفصیلي متن د ډیزاین مرجع دي.