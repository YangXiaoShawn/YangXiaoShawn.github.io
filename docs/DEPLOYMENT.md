# Deployment

## Destinations

- GitHub Pages: https://yangxiaoshawn.github.io/
- Site repository: https://github.com/YangXiaoShawn/YangXiaoShawn.github.io
- CasualLab repository: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/CasualLab
- Macroeconomics repository: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/Macroeconomics
- Mortgage Rate Lock-In repository: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/RealEstate
- Tariff Incidence repository: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/TariffIncidence
- Microstructure repository: https://github.com/YangXiaoShawn/open-economic-quant/tree/main/Microstructure
- Hugging Face Dataset: https://huggingface.co/datasets/ShawnChamberlain/open-economic-quant-research-data
- Hugging Face Space: https://huggingface.co/spaces/ShawnChamberlain/open-economic-quant-research-observatory

## Release order

1. Run `make build` and `make verify`.
2. Commit and push the site repository to `main`. That push runs `.github/workflows/deploy-pages.yml`. The workflow, not the branch, publishes GitHub Pages.
3. Push each compact project copy to its standalone GitHub repository.
4. Package or synchronize the full research dataset, excluding local environments and caches.
5. Deploy `apps/space/` and confirm its Dataset connection.
6. Run `make verify-online` and record the resulting revisions in `DEPLOYMENT_REPORT.md`.

## Authentication

Use authenticated `gh` and `hf` sessions. Never place a personal access token in a command file, tracked configuration, shell history, or CI log. GitHub Actions uses the `HF_TOKEN` secret and non-secret repository variables.

## GitHub Pages

GitHub Pages is published only by `.github/workflows/deploy-pages.yml` on every push to `main`. The workflow stages the public site with `scripts/stage_site.py` and uploads that directory. The `main` branch is not a Pages source, and there is no second branch deployment.

The staged site is the website: `index.html`, `404.html`, `robots.txt`, `sitemap.xml`, `feed.xml`, `assets/`, `projects/`, and the section directories. Repository Markdown, `scripts/`, `manifests/`, `apps/` (Hugging Face Space source), `build/` (Hugging Face dataset source), `docs/`, `content/`, and `.github/` stay in git and are not uploaded.

HTML paths are relative, so the same pages work at the site root and in a local preview.

## Hugging Face

The Dataset and Space deployment scripts are idempotent. The Space supports `HF_DATASET_REPO`, `HF_DATASET_REVISION`, `SITE_URL`, and `GITHUB_REPOSITORY_URL` without storing credentials.
