# Setup Instructions

## Environment Variables

This project requires a Google Gemini API key to function. Follow these steps to set it up:

### 1. Create a `.env` file

In the `Consultant` directory, create a file named `.env` with the following content:

```
GEMINI_API_KEY=your_actual_api_key_here
```

### 2. Get your Gemini API Key

1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the generated API key
5. Paste it in your `.env` file

### 3. Security Note

- The `.env` file is already in `.gitignore` and will NOT be committed to GitHub
- Never share your API key publicly
- The `.env.example` file is a template without the actual key

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Server

```bash
python manage.py runserver
```

The server will automatically load the API key from the `.env` file.
