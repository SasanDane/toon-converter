# toon-converter
Web App GUI for converting between JSON, TOON, and YAML

<img width="1541" height="1407" alt="TOON-Preview" src="https://github.com/user-attachments/assets/3c355a1e-785c-42f2-af43-158e80779115" />


Live at: https://toonconverter.web.app

## What is TOON?
Token-Oriented Object Notation (TOON) – Compact, human-readable, schema-aware JSON for LLM prompts.
See official website for more details: https://toonformat.dev/
Official GitHub Repo: https://github.com/toon-format/toon

## Main Features:
- Convert between JSON, TOON, and YAML formats.
- User-friendly web interface built with React, TailwindCSS, and Monaco Editor.
- Backend API built with FastAPI for handling conversions.

## Project Structure
```plaintext
toon-converter/
├── backend/                # FastAPI backend for handling conversions
│   ├── main.py             # Entry point for the backend
│   ├── converters/         # Conversion logic for JSON, TOON, and YAML
│   └── requirements.txt    # Backend dependencies
├── frontend/               # React-based frontend
│   ├── src/                # Source code for the frontend
│   ├── public/             # Static assets
│   └── package.json        # Frontend dependencies
└── README.md               # Project documentation
```

## Installation
### Prerequisites
- Node.js (v16 or higher)
- Python (v3.9 or higher)
- Yarn (optional, but recommended)

### Backend Setup
1. Use Docker to build and deploy to cloud
    ```bash
    docker build -t toon-converter-backend ./backend
    docker run -d -p 8000:8000 toon-converter-backend
    ```
2. For added security set the Environment Variable for CORS to limit API to the designated frontend host
    ```bash
    CORS_ORIGINS=https://your-frontend-project.provider.com
    # or for development
    CORS_ORIGINS=http://localhost:3000,https://your-frontend-project.provider.com
    ```

### Frontend Setup
1. Navigate to the `frontend` directory:
    ```bash
    cd frontend
    ```
2. Install dependencies using npm or yarn:
    ```bash
    npm install
    # or
    yarn install
    ```
3. Start the development server:
    ```bash
    npm start
    # or
    yarn start
    ```
4. Build static files for deployment
    ```bash
    npm run build
    # or
    yarn build
    ```
5. Set the Environment Variable for backend URL
    ```bash
    REACT_APP_BACKEND_URL=https://your-backend-cloud-project.provider.com
    ```

## License
MIT License. See `LICENSE` file for details.
