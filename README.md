# 0 Sprawdź czy masz Pythona

Otwórz PowerShell i wpisz:
python --version

Powinno być:
Python 3.11.x

Jeśli nie – pobierz z https://www.python.org/downloads/

⚠ ZAZNACZ „Add Python to PATH” w instalatorze.

# 1 Przejdź do katalogu projektu

Sprawdź czy widzisz pliki:
Musi być m.in.:
kg_texts_sources.faiss
kg_texts_sources.npz
app.py
requirements.txt

# 2 Utwórz środowisko virtualenv

python -m venv .venv

# 3 Zezwól PowerShellowi na aktywację venv (tylko raz)

Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 4 Aktywuj środowisko

.\.venv\Scripts\Activate.ps1

Prompt MUSI wyglądać tak:

(.venv) C:\Users\OskarWilda\RAG-project>

# 5 Zainstaluj zależności

pip install -r requirements.txt

# 6 Zainstaluj Ollama

Pobierz i zainstaluj:

👉 https://ollama.com/download/windows

Po instalacji zamknij wszystkie PowerShelle i otwórz nowe okno.

Sprawdź:
ollama --version

# 7 Uruchom Ollama

W nowym PowerShellu:
ollama serve
Zostaw to okno otwarte.

# 8 Pobierz model

W DRUGIM oknie PowerShell:
ollama pull llama3.1:8b

# 9 Uruchom aplikację

W oknie z aktywnym .venv:
streamlit run app.py

Zobaczysz:
Local URL: http://localhost:8501
Otwórz w przeglądarce.

