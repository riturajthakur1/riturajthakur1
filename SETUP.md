# GitHub Telemetry Profile Setup (`@riturajthakur1`)

Everything in this folder is ready to push as your special GitHub profile repository (`riturajthakur1/riturajthakur1`). Your entire `README.md` is a unified 2-column dark **GitHub Telemetry** dashboard containing your **About**, **Contact**, **Overview Stats**, **IST Coding Habits**, **Tech Stack**, **PageSpeed Insights**, **3D Isometric Contributions Calendar**, **Languages**, **Selected Work**, and **Open-Source Highlights**.

> **Note:** `preview.html` is listed in `.gitignore` so your local browser preview won't be pushed to GitHub.

---

## 1. Create & Push the Profile Repository

Run this inside this folder:

```bash
git init -b main
git add .
git commit -m "feat: add unified GitHub telemetry profile README"
gh repo create riturajthakur1/riturajthakur1 --public --source=. --remote=origin --push
```

Your telemetry dashboard will appear automatically on `https://github.com/riturajthakur1`.

---

## 2. Automatic 12-Hour Live Telemetry Updates

Unlike third-party widgets that drop custom sections, `.github/workflows/metrics.yml` runs the zero-dependency script at `.github/scripts/generate_telemetry.py` every 12 hours to refresh:
- GitHub overview stats (`repos`, `stars`, `PRs`, `issues`, `streak`, `disk usage`)
- 24-hour & weekday coding habits (**IST · UTC+05:30**)
- 3D isometric contributions calendar (last 18 weeks)
- Most used languages stacked bar & legend
- Google PageSpeed Insights scores for `https://www.riturajthakur.me/`

It works **immediately** using GitHub's built-in `GITHUB_TOKEN` — no extra setup required.
- *(Optional)* To include private contribution counts, add a Classic PAT (`read:user`, `public_repo`) as a repo secret named `METRICS_TOKEN`.
- *(Optional)* To avoid Google PageSpeed anonymous quota limits, add a PageSpeed API key as `PAGESPEED_API_KEY`.
- Trigger an immediate refresh anytime:
  ```bash
  gh workflow run metrics.yml --repo riturajthakur1/riturajthakur1
  ```

---

## 3. Pin Your Best 6 Repositories

On `https://github.com/riturajthakur1`, click **Customize your pins** and select:

1. `Mental_Health_Score` *(MindMetric — full-stack ML flagship)*
2. `4ce-dev` *(Three.js + custom GLSL interactive workbench)*
3. `ai-trip-planner` *(LangGraph + Gemini catalog-grounded agent)*
4. `lernova-attendsheets` *(Multi-role attendance & anti-proxy QR system)*
5. `dental-clinic-ai-call-agent` *(n8n + voice AI booking workflow)*
6. `portfolio` *(Personal Next.js 16 portfolio site)*

---

## 4. Repo Hygiene Checklist

A few of your public repositories are missing descriptions or topics. Run these ready-to-paste commands to polish them:

```bash
gh repo edit riturajthakur1/portfolio \
  --description "Personal developer portfolio built with Next.js 16, React 19, TypeScript, and Tailwind v4 — featuring live GitHub activity and dual-theme animated banners." \
  --add-topic nextjs,typescript,tailwindcss,portfolio,react

gh repo edit riturajthakur1/4ce-dev \
  --add-topic nextjs,threejs,webgl,glsl,typescript,ai-agents

gh repo edit riturajthakur1/ai-trip-planner \
  --add-topic python,langgraph,gemini,llm-agents,streamlit

gh repo edit riturajthakur1/lernova-attendsheets \
  --add-topic typescript,react,qr-code,attendance,fullstack

gh repo edit riturajthakur1/dental-clinic-ai-call-agent \
  --add-topic python,n8n,voice-ai,automation,whisper

gh repo edit riturajthakur1/off-nutrition-price-analysis \
  --description "Exploratory nutrition and price analysis using Open Food Facts datasets." \
  --add-topic python,data-analysis,openfoodfacts,eda

gh repo edit riturajthakur1/tech-salary-predictor \
  --description "Machine learning pipeline predicting tech compensation from survey features." \
  --add-topic python,machine-learning,jupyter-notebook,scikit-learn

gh repo edit riturajthakur1/Visual-Research-Browser-Tab-Manager-csi-tsec-tech \
  --description "Visual research browser tab manager built with TypeScript." \
  --add-topic typescript,browser-extension,productivity
```
