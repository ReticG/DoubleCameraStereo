@echo off
echo 切换到 SGBM 256 保底配置（已知能工作）...

powershell -Command "(Get-Content config\settings.yaml) -replace 'method: \"BM\"', 'method: \"SGBM\"' | Set-Content config\settings.yaml"
powershell -Command "(Get-Content config\settings.yaml) -replace 'num_disparities: \d+', 'num_disparities: 256' | Set-Content config\settings.yaml"
powershell -Command "(Get-Content config\settings.yaml) -replace 'block_size: 21', 'block_size: 11' | Set-Content config\settings.yaml"

echo 完成！配置已恢复为 SGBM 256（桶能测到，椅子不行）
echo 现在运行: python src/main.py
pause
