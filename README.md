# Store KPI Dashboard + AI Assistant

Streamlit dashboard for the store's order data (`data/orders.csv`) with a chat
assistant (Google Gemini) that answers revenue questions, e.g. revenue of the
last 30 days or the previous week, by product category or region.

## API key security

The Gemini API key is **never** in the code or in this repository:

- The app reads it at runtime with `st.secrets["GEMINI_API_KEY"]`.
- Locally it lives in `.streamlit/secrets.toml`, which is listed in `.gitignore`
  (together with `.env` files), so git never commits it.
- On Streamlit Community Cloud it is stored in *App settings → Secrets*,
  which is encrypted and only visible to the app owner.
- The git history of all branches was checked: no key was ever committed.

If a key is ever exposed, delete it at https://aistudio.google.com/apikey and
create a new one.

## Run locally

```bash
pip install -r requirements.txt
mkdir -p .streamlit
echo 'GEMINI_API_KEY = "your-key"' > .streamlit/secrets.toml
streamlit run Dashboard.py
```
