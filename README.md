# ComexStat Dashboard — Carnes & Lácteos

Dashboard web em tempo real com dados da API pública do MDIC/ComexStat.

## Estrutura

```
comexstat_site/
├── backend/
│   ├── app.py            ← API Flask (servidor)
│   └── requirements.txt  ← bibliotecas Python
└── frontend/
    └── index.html        ← site (único arquivo)
```

---

## Rodando localmente (para testar)

### 1. Backend
```bash
cd backend
pip install -r requirements.txt
python app.py
```
O servidor sobe em http://localhost:5000

### 2. Frontend
Abra o arquivo `frontend/index.html` direto no navegador.
A linha `const API_URL = "http://localhost:5000"` já aponta para o backend local.

---

## Deploy na internet (Render.com — gratuito)

### Passo 1 — Criar conta no GitHub
Acesse github.com e crie uma conta gratuita.
Crie um repositório novo e faça upload de todos os arquivos.

### Passo 2 — Deploy do Backend no Render
1. Acesse render.com e crie conta (pode entrar com o GitHub)
2. Clique em **New → Web Service**
3. Conecte seu repositório GitHub
4. Configure:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Plan**: Free
5. Clique em **Create Web Service**
6. Aguarde o deploy. Você receberá uma URL tipo:
   `https://comexstat-api.onrender.com`

### Passo 3 — Atualizar o Frontend
No arquivo `frontend/index.html`, troque a linha:
```javascript
const API_URL = "http://localhost:5000";
```
Pela URL do Render:
```javascript
const API_URL = "https://comexstat-api.onrender.com";
```

### Passo 4 — Hospedar o Frontend
**Opção A — Netlify (recomendado):**
1. Acesse netlify.com
2. Arraste a pasta `frontend` para a área de deploy
3. Pronto! Você recebe uma URL pública.

**Opção B — GitHub Pages:**
1. No repositório GitHub, vá em Settings → Pages
2. Selecione a branch e a pasta `/frontend`
3. Aguarde alguns minutos.

---

## Funcionalidades

- **Categorias**: Suínos, Aves, Lácteos (Exp. e Imp.)
- **Período**: 1997 até o mês atual
- **Cards**: FOB total, Volume KG, Preço médio/tonelada, Registros
- **Gráficos**: Evolução mensal, Top 10 países, Preço por tonelada, Estados
- **Tabela**: Top 15 portos/aduanas de saída com participação %

---

## Observações

- A API do ComexStat é pública e gratuita (sem autenticação)
- Dados com defasagem de ~30 dias
- No plano gratuito do Render, o servidor "dorme" após 15 min sem uso
  (a primeira consulta após inatividade pode demorar ~30 segundos)
