# 最终报告

- `FogSearch_final_report.md`：报告原文（英文，Markdown）。所有数字来自 `results/audio-full-mixture/`。
- `FogSearch_final_report.pdf`：导出的 PDF。

重新导出 PDF（需要 pandoc 和 Playwright/Chromium）：

```bash
pandoc report/FogSearch_final_report.md -s --embed-resources --resource-path=report -c report/report.css -o /tmp/report.html
# 然后用浏览器打开 /tmp/report.html 打印为 PDF（或用 Playwright 的 page.pdf）
```
