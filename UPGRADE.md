# EuroLLM for the English announcements

Announcer uses [EuroLLM-9B-Instruct](https://huggingface.co/utter-project/EuroLLM-9B-Instruct) to translate the department's latest 10 announcements. It sends the title and body text together with a short university glossary, checks dates, times and course codes, and keeps the original formatting and links. The [quantized model weights](https://huggingface.co/lmstudio-community/EuroLLM-9B-Instruct-GGUF) run on GitHub Actions without an API key.

If EuroLLM is already installed in the repository, upload the updated `scripts` folder and `UPGRADE.md` to `main`. Start a new **refresh** run from `main` to use the updated scripts.

## Update the Announcer repository

1. Extract the ZIP. On the main page of `Announcer`, choose **Add file → Upload files**. Drag in the `public` and `scripts` folders and `UPGRADE.md`. Commit them to `main`.
2. Open `.github/workflows/announcements.yml` on GitHub and click the pencil icon. Replace the contents with the matching file from the ZIP and commit to `main`.
3. Go to **Actions → Refresh English announcements → Run workflow**. Keep the branch on `main` and the mode on **refresh**. Click the green **Run workflow** button in the menu to start the job.
4. Open the new run. When **Publish the updated data** succeeds, reload the public Netlify page. The footer will show EuroLLM once the new list loads.

The first run downloads about 5.6 GB of model weights and translates the full list. The twice-daily schedule then reuses complete translations for unchanged notices. EuroLLM translates the whole passage first. The script restores original dates, times, numbers, codes, and links when each detail can be matched safely. It retries an ambiguous passage with markers for its source details. If the retry also fails, readers see the relevant Greek passage and the next run retries it. The optional **preview** mode puts five sample translations in the run summary for review.

## Run a batch on a Colab GPU

Select a GPU runtime in Colab and extract the ZIP into the notebook workspace. Install `lxml` and `huggingface-hub`, then install a [CUDA-enabled build of llama-cpp-python](https://llama-cpp-python.readthedocs.io/en/latest/#installation) that matches the runtime. From the extracted directory, run the following command in a shell cell.

```bash
EUROLLM_GPU_LAYERS=-1 python scripts/refresh.py --output /content/announcements.json
```

Pass the current `announcements.json` as `--previous` to reuse completed translations. To publish the result, upload the new file to the root of the `announcements-data` branch. Netlify reads it from that branch. The GitHub workflow uses a CPU for its scheduled refreshes.
