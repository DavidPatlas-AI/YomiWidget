@echo off
cd /d "C:\Users\DAVID\Documents\YomiWidget"
"C:\Program Files\GitHub CLI\gh.exe" auth login --web
"C:\Program Files\GitHub CLI\gh.exe" repo create yomi-widget --public --source . --push --description "Hebrew desktop widget for Windows - by David Patlas"
"C:\Program Files\GitHub CLI\gh.exe" release create v1.0.0 "dist\YomiWidget.exe" "yomi_data.json" --title "YomiWidget v1.0.0 - First Release" --notes "ויג'ט שולחן עבודה יהודי ליומיום. נוצר על ידי דוד פטלס."
echo.
echo === הועלה בהצלחה! ===
"C:\Program Files\GitHub CLI\gh.exe" repo view --web
pause
