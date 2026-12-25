# Department of Philosophy announcements in English

This project displays the latest 20 announcements from the University of Ioannina’s Department of Philosophy. GitHub Actions pulls the public Greek WordPress posts and translates the titles and notice text with the same [Helsinki-NLP OPUS-MT model](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-el-en) used in the Colab notebook. It keeps publication dates, links to the Greek originals, and links to attachments. Linked documents can be translated separately.

## Deploy it

1. Extract the ZIP and upload the project to a **public GitHub repository**. Include `.github/workflows/announcements.yml`. The repository and its generated data branch contain the app’s code and public announcement translations.
2. In GitHub, open **Actions → Refresh English announcements → Run workflow** once. The first run downloads the translation model and creates the `announcements-data` branch. In the workflow’s log, look for `Prepared 20 announcements` and a successful **Publish the updated data** step.
3. In Netlify, import the GitHub repository as a new project and deploy from its **default branch**. The build settings are in `netlify.toml`. Keep branch deploys disabled for `announcements-data`. Netlify uses its `REPOSITORY_URL` build variable to find the data branch. If you need to supply the repository manually, set the Netlify build variable `ANNOUNCEMENTS_REPOSITORY` to `OWNER/REPO` and deploy again.
4. Open the public `netlify.app` URL and confirm the list and an original-post link. Use that URL as the destination of your Bricks **Announcements in English** button. You can also use it as the `src` of an iframe.

GitHub checks for new or edited notices about every 12 hours. An editor with repository access can also use **Run workflow**. The site reads the latest successful data file and shows its update date. A failed refresh leaves the previous data available. The homepage updates independently of Netlify production deploys. Allow a few minutes for a new snapshot to reach caches.

## Costs and maintenance

- The model runs on the GitHub runner, with no translation API key. GitHub Actions includes standard hosted runners for public repositories. GitHub may pause scheduled workflows on inactive public repositories after 60 days. Re-enable the workflow in **Actions** if prompted.
- Netlify’s credit-based Free plan includes a monthly credit allowance. Production deploys and site traffic count toward it. Data-only refreshes do not create production deploys when branch deploys are disabled for the data branch.
- The default source is the department’s public [WordPress posts endpoint](https://philosophy.uoi.gr/wp-json/wp/v2/posts). The 20 newest posts from that endpoint matched the department’s announcements archive when checked. If the site later moves announcements into a different collection or mixes other content into the feed, set the GitHub Actions repository variable `ANNOUNCEMENTS_SOURCE_URL` to the appropriate public REST collection on `philosophy.uoi.gr`. Existing category filters in that URL are preserved.

## Run locally

With Node.js, Python 3.12 and pip installed, run the commands below from the project directory. A virtual environment is recommended for the Python dependencies.

```sh
node scripts/netlify-build.mjs
python -m pip install 'torch>=2.6,<3' --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r scripts/requirements.txt
python scripts/refresh.py --output dist/announcements.json
python -m http.server 8000 --directory dist
```

Open [localhost:8000](http://localhost:8000/). Use the same `dist/announcements.json` path for `--previous` and `--output` on later local runs to reuse the existing translations. On macOS, install PyTorch from the default pip index by omitting the `--index-url` option.
