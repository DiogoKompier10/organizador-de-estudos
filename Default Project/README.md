# Organizador de Estudos da Faculdade

Sistema web para organizar disciplinas, avaliações e notas, com autenticação por usuário. Para cada disciplina, o sistema calcula a média atual e a **nota necessária nas avaliações restantes** para atingir a média de aprovação.

> **Deploy (Render):** adicione aqui o link do deploy quando publicar, por exemplo: `https://seu-app.onrender.com`

## Funcionalidades

- **Autenticação**: cadastro, login (JWT) e sessão por usuário.
- **CRUD de disciplinas**: criar, listar, editar e excluir disciplinas, com média de aprovação configurável.
- **CRUD de avaliações**: cadastrar provas/trabalhos com data, peso (%) e nota (opcional enquanto pendente).
- **Cálculo automático**: média atual ponderada, peso avaliado/total e nota necessária nas avaliações restantes para passar (ou indicação de aprovado/inatingível/reprovado).
- **Front-end**: interface web em HTML/CSS/JS consumindo a API.
- **Testes automatizados**: `pytest` com banco SQLite em memória.
- **CI**: GitHub Actions executando os testes em push/PR.

## Stack

- **Backend**: Python, FastAPI, SQLAlchemy, Pydantic
- **Banco**: MySQL (produção/dev) — compatível com SQLite para testes
- **Auth**: OAuth2 password flow + JWT (`python-jose`) + hash de senha (`passlib/bcrypt`)
- **Front-end**: HTML, CSS, JavaScript (vanilla)
- **Testes/CI**: pytest, httpx, GitHub Actions

## Modelagem relacional

- **users**: `id`, `name`, `email` (único), `hashed_password`, `created_at`
- **disciplines**: `id`, `name`, `passing_grade`, `owner_id` (FK -> users, cascade delete), único por (`owner_id`, `name`)
- **assessments**: `id`, `title`, `exam_date`, `weight`, `score` (nullable), `discipline_id` (FK -> disciplines, cascade delete)

Relações: um usuário tem várias disciplinas; uma disciplina tem várias avaliações. Todas as consultas são filtradas pelo usuário autenticado.

## Como rodar localmente

### 1. Pré-requisitos

- Python 3.12+
- MySQL 8+ (ou use SQLite apenas para teste rápido)

### 2. Configuração

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edite `.env` com sua conexão MySQL e uma `SECRET_KEY` segura:

```env
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/study_organizer
SECRET_KEY=uma-chave-secreta-bem-grande
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Crie o banco no MySQL:

```sql
CREATE DATABASE study_organizer CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 3. Executar

```bash
uvicorn app.main:app --reload
```

Abra `http://127.0.0.1:8000`. A documentação da API fica em `http://127.0.0.1:8000/docs`.

## Testes

```bash
pytest -q
```

Os testes usam SQLite em memória (configurado em `tests/conftest.py`), sem depender de MySQL.

## Deploy no Render

1. Suba o projeto para um repositório GitHub.
2. No Render, crie um **Web Service** apontando para o repo.
3. Configure:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Adicione variáveis de ambiente:
   - `DATABASE_URL` = URL MySQL (ex.: banco MySQL do Render/PlanetScale/Railway; formato `mysql+pymysql://...`)
   - `SECRET_KEY` = chave secreta forte
   - `ALGORITHM` = `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES` = `60`
5. Após o deploy, coloque o link público no topo deste README.

## Estrutura do projeto

```text
.
├── app/
│   ├── core/           # config, database, security, deps
│   ├── models/         # modelos SQLAlchemy (User, Discipline, Assessment)
│   ├── routers/        # rotas de auth e disciplinas/avaliações
│   ├── schemas/        # schemas Pydantic
│   ├── static/         # front-end (HTML/CSS/JS)
│   ├── main.py         # app FastAPI
│   └── services.py     # cálculo de média/nota necessária
├── tests/              # testes pytest
├── .github/workflows/  # CI (GitHub Actions)
├── .env.example
├── requirements.txt
└── README.md
```

## API (resumo)

- `POST /auth/register` — cadastro
- `POST /auth/login` — login (retorna JWT)
- `GET /auth/me` — usuário atual
- `GET/POST /disciplines` — listar/criar disciplinas
- `GET/PUT/DELETE /disciplines/{id}` — detalhe/editar/excluir disciplina
- `POST /disciplines/{id}/assessments` — criar avaliação
- `PUT/DELETE /disciplines/{id}/assessments/{aid}` — editar/excluir avaliação
