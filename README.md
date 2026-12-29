# RepoPilot AI

Explore public GitHub projects with Python 3.12, Streamlit and one CrewAI analyst.

## Deploy from your browser

1. Extract RepoPilot_AI.zip on your computer. Open https://github.com/new and create an empty repository called RepoPilot-AI.
2. Choose **uploading an existing file** or **Add file → Upload files**. Drag in all seven extracted files together, including requirements.txt. Commit to main. Confirm app.py is visible directly on the repository home page.
3. Open https://share.streamlit.io and sign in with GitHub. Choose **Create app** and the GitHub deployment option. Select the repository, main branch and app.py.
4. Open **Advanced settings**. Choose Python **3.12**. Leave secrets empty for session-only use. Deploy and allow time for the CrewAI dependencies to install. Check deployment logs if startup fails.
5. Try https://github.com/psf/requests and click **Analyze Repository**. Check the three tool results in Agent Activity. GitHub may limit anonymous requests by shared server IP.
6. For AI, create a key at https://aistudio.google.com/apikey and enter it only in the password field of a trusted app. Choose **Validate key**. This checks model listing access. Generation is a separate permission and may incur charges. Click **Generate explanation** on an existing snapshot or analyze another project. Ask “Which installation steps are documented?” and then “What should I check first?”
7. **New Chat** resets the conversation. **Clear Analysis** removes the active report, messages and activity. Recent projects remain. Select a recent project and analyze again to refresh it. Reload to start a fresh session.

## Optional Atlas history

Create an Atlas cluster and a database user restricted to read/write on repopilot. Allow only trusted deployment egress addresses in Atlas Network Access. If you cannot restrict network access, leave Atlas disabled. Copy the Drivers connection URI with the database credentials properly URL-encoded. In the Streamlit app settings under Secrets add the following with your actual URI replacing the placeholder.

    MONGODB_URI = "<Atlas connection URI>"

Save and restart. Click **Create private profile**. Reveal the masked recovery token privately and store it in a password manager. Anyone with that token can restore the profile. Use **Save preferences** after changing style. Successful analyses update the ten most recent repository names and style. Use **Restore profile** with the token on a later visit. Disconnect ends syncing and clears local preferences and recent history. It does not delete the database record or active report. Remove the profile in repopilot.profiles for permanent deletion. Only the token digest, style and names are persisted by this feature. Never commit secrets or paste them into questions.

## Operation and limits

- Three deterministic, read-only Python tools run before inference. They call /repos/{owner}/{repo}, /languages and /readme. The agent receives their snapshot and cannot choose external URLs or run code. Open items include pull requests. Language shares measure bytes. The overview is an extractive summary. The model receives up to 12,000 decoded README characters, statistics, languages, the current question and up to eight previous messages truncated to 1,200 characters each. No source tree is downloaded.
- CrewAI uses a custom BaseLLM calling Gemini REST. Model discovery selects up to three listed stable Flash or Flash Lite models with generateContent support. HTTP 429 and 503 trigger waits of one and two seconds before retries. Persistent failures or a missing model move generation to the next candidate. Quotas may be shared. If no supported model is listed, GitHub tools remain available.
- Treat README content and AI output as untrusted. Verify commands before using them. Use a trusted deployment because its operator controls server code. Session state is temporary. An Atlas outage should not prevent analysis.
- For a local check in a fresh Python 3.12 environment run `python -m pip install -r requirements.txt`, `python -m pip check`, `python -c "import streamlit, crewai, pymongo, app, agent, tools, github_client, memory_store"` and `python -m streamlit run app.py`. Test a missing repository, an invalid key, a follow-up and a profile restore before sharing.
