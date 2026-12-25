# EuroLLM for the English announcements

Announcer uses [EuroLLM-9B-Instruct](https://huggingface.co/utter-project/EuroLLM-9B-Instruct) to translate the department's latest 10 announcements. It sends the title and body text together with a short university glossary, checks dates, times and course codes, and keeps the original formatting and links. The [quantized model weights](https://huggingface.co/lmstudio-community/EuroLLM-9B-Instruct-GGUF) run on GitHub Actions without an API key.

If EuroLLM is already installed in the repository, upload the updated `scripts` folder and `UPGRADE.md` to `main`. Start a new **refresh** run from `main` to use the updated scripts.

## Update the Announcer repository

1. Extract the ZIP. On the main page of `Announcer`, choose **Add file → Upload files**. Drag in the `public` and `scripts` folders and `UPGRADE.md`. Commit them to `main`.
2. Open `.github/workflows/announcements.yml` on GitHub and click the pencil icon. Replace the contents with the matching file from the ZIP and commit to `main`.
3. Go to **Actions → Refresh English announcements → Run workflow**. Keep the branch on `main` and the mode on **refresh**. Click the green **Run workflow** button in the menu to start the job.
4. Open the new run. When **Publish the updated data** succeeds, reload the public Netlify page. The footer will show EuroLLM once the new list loads.

The first run downloads about 5.6 GB of model weights and translates the full list. The twice-daily schedule then reuses complete translations for unchanged notices. If a checked translation fails, the app keeps the relevant Greek text, marks that notice, and retries it on the next run. The optional **preview** mode puts five sample translations in the run summary for review.
