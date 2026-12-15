# 🔥 HF Daily Reviews by @doomgrad

Welcome to the reviews repository for HF Daily Papers! This project gathers insights and reviews of machine learning and AI research papers, and presents them in a creative and informative manner via Claude, GPT-4o, FLUX and others.

<img src="img/gen_image.png" alt="Top Papers Logo" width="640px" />

👉 [HFday.ru](https://hfday.ru)

🔺 [@doomgrad](https://t.me/doomgrad)

## Features

- 📚 Classification by topics
- 📅 Sorting by publication date and HF addition date
- 🔄 Reviews every 6 hours on weekdays and every 12 hours on weekends
- 💻 Hosted on GitHub
- 🌏 English, Russian, and Chinese
- 📈 Top by week/month (in progress)

## GitHub Actions Deployment

Claude and GPT requests, including structured output and embeddings, use [OpenRouter](https://openrouter.ai/docs/quickstart) through the OpenAI SDK. Set `OPENROUTER_API_KEY` in your local environment and add a repository Actions secret with the same name in GitHub. Both review workflows use this secret; `CLAUDE_KEY` and `OPENAI_KEY` are no longer required.

The daily reviews and topic classification use `anthropic/claude-haiku-5.5`; user-requested reviews use `anthropic/claude-sonnet-5.5` with low reasoning effort. GPT-4o mini workloads use `openai/gpt-6-luna`, and the GPT-4o fallback uses `openai/gpt-6.1-terra`, both with reasoning disabled. Embeddings use `openai/text-embedding-3-small` to preserve compatibility with existing vectors.

Run the manual **Check OpenRouter integration** workflow to verify all four chat models, structured output, and embeddings with small live requests. Locally, run `python -m scripts.check_openrouter` with `OPENROUTER_API_KEY` set.

**Check HFDay schedule** targets 01:37, 07:37, 13:37 and 19:37 UTC Monday through Friday, and 07:37 and 19:37 UTC on weekends. GitHub [can delay or drop scheduled events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), so a lightweight check runs every 20 minutes. It compares the latest due time today with `time_utc` in `hf_papers.json` on `main`. If the feed is behind and no review is queued or running, it dispatches **Issue Doomgrad Paper Review** once. Failed generation leaves the feed timestamp unchanged so a later check can retry.

The generator runs `main.py` and pushes the review to `main`. **Publish HFDay to GitHub Pages** deploys [HFday.ru](https://hfday.ru) after a successful run. To force a fresh issue, run the generator manually. To retry only deployment, run the Pages workflow.

## License

This project is licensed under the MIT License. Feel free to use and modify it as needed.

---
Enjoy exploring the world of machine learning papers with our unique, creatively generated reviews! Stay tuned and keep learning! 💾🛠️🧠

### GitHub Pages payload

The review workflows still generate and commit the same files, including their
caches and logs. The separate **Publish HFDay to GitHub Pages** workflow stages
only tracked files, excluding the two processing caches and logs. It resizes
JPEG covers under `assets/pdf/title_img/` and backgrounds under `img/` to at
most 640 pixels on their longest edge when the result is smaller. It never rewrites the checkout, and all published archive
and image paths stay the same.

To validate or stage locally from a complete checkout:

```sh
python -m pip install Pillow==13.0.0
python -m unittest discover -s tests -v
python scripts/build_pages.py --output /tmp/hfday-pages
```

Choose a new output directory outside the checkout. Before switching the live
site, run the workflow on a feature branch with **Run workflow** to check the
artifact without deploying it (the workflow must already exist on the default
branch for this trigger). Deployments are restricted to `main`.

For the one-time cutover, merge the workflow, select **GitHub Actions** under
**Settings → Pages → Build and deployment → Source**, keep the existing custom
domain, and run **Publish HFDay to GitHub Pages** on `main`. Verify the homepage,
an archived page and their covers on the custom domain. Subsequent successful
scheduled and requested-review workflows trigger publication. Switching the
source back to the previous branch/folder is the rollback; the generator's
output is unaffected.
