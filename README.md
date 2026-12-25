# Buxx IA

Chat app built with Streamlit and OpenRouter. The default model ID is
`openrouter/free`; edit it in the sidebar to select another model supported by
your OpenRouter account.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

In the app sidebar, enter an OpenRouter API key and choose a model. You can
also configure the key in `.streamlit/secrets.toml`:

```toml
OPENROUTER_API_KEY = "your-key"
```

Never commit API keys. The included `.gitignore` excludes the local secrets
file and conversation database.

## Deploy on Streamlit Community Cloud

Create a new app from this GitHub repository and select `app.py` as the entry
point. Add `OPENROUTER_API_KEY` under the app's **Settings → Secrets** only if
you trust everyone who can access the app: a public app with a server-side key
allows visitors to consume that account's API quota. Otherwise, each user can
enter their own key in the sidebar.

The app's local SQLite conversation history is stored on the hosting
filesystem and may not persist across redeployments or restarts.
