@echo off
echo 切换到 BM 384 配置...

powershell -Command "(Get-Content config\settings.yaml) -replace 'num_disparities: 448', 'num_disparities: 384' | Set-Content config\settings.yaml"

echo 完成！配置已更新为 BM 384
echo 现在运行: python src/main.py
pause
