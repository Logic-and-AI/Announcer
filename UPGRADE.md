# Preview EuroLLM for the English announcements

This upgrade adds an open-weight Greek-to-English option to the existing Announcer project. Its [EuroLLM-9B-Instruct model](https://huggingface.co/utter-project/EuroLLM-9B-Instruct) supports Greek and English under Apache 2.0. The GitHub runner downloads the [quantized model weights](https://huggingface.co/lmstudio-community/EuroLLM-9B-Instruct-GGUF) and runs them on its CPU. The model download is about 5.6 GB. The first run may take several minutes to install the runtime and fetch the model.

The original schedule continues with OPUS-MT until you select EuroLLM for production. EuroLLM receives the title and body text in context with a short university glossary. The publisher preserves the HTML structure and links. Times, numeric dates, figures, and codes are protected and checked before any candidate is published.

## Install the upgrade in the existing repository

1. Extract the ZIP. On the main page of your `Announcer` repository, use **Add file → Upload files**. Drag the `public` and `scripts` folders from the ZIP into the upload area. Commit the updated files to `main`.
2. In GitHub, open `.github/workflows/announcements.yml` on `main` and click **Edit this file**. Replace the contents with the matching workflow file from the ZIP. Commit to `main`.
3. Go to **Actions → Refresh English announcements → Run workflow**, select **preview**, and start it. When it finishes, open the run’s **Summary**. It compares five recent notices with their current translations and links to the Greek originals. The preview leaves `announcements-data` untouched.

## Use EuroLLM for scheduled translations

After reviewing the preview, open the repository’s **Settings → Secrets and variables → Actions → Variables**. Create a repository variable called `ANNOUNCEMENTS_TRANSLATOR` with the value `eurollm`. Then start **Refresh English announcements** in **refresh** mode. GitHub will regenerate the latest 20 announcements. Later scheduled runs reuse translations for unchanged notices. The Netlify page reads the regenerated data at the same address.

Set the repository variable to `opus` and run **refresh** to switch back. A failed translation or validation leaves the last published list available. Review names, deadlines, and administrative wording in the preview alongside the Greek originals. Linked attachments can be translated separately.
