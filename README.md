# 🛒 E-commerce SQL Analytics & Estoque

Um sistema web completo desenvolvido em **Python (Flask)** integrado a um banco de dados relacional **SQLite**, focado em **SQL Avançado (JOINs, Agregações, GROUP BY)** e operações **CRUD completas** para gestão de estoque e finanças.

---

## ✨ Funcionalidades

- **Dashboard Financeiro (Analytics SQL):** Cálculo automático de faturamento total, número de pedidos e ticket médio utilizando funções de agregação (`SUM`, `COUNT`, `AVG`).
- **Relatório de Produtos Mais Vendidos:** Consulta relacional combinando múltiplos `JOIN`s com `GROUP BY` e ordenação por volume de vendas.
- **Alerta de Estoque Baixo:** Filtro condicional automatizado direto no SQL para produtos com estoque crítico (menor ou igual a 10 unidades).
- **CRUD de Produtos & Categorias:** Gestão completa para cadastrar, editar e excluir itens e categorias de forma dinâmica, mantendo a integridade referencial via Chaves Estrangeiras (`FOREIGN KEY`).

---

## 🛠️ Tecnologias Utilizadas

- **Python & Flask** (Backend e rotas HTTP)
- **SQLite** (Banco de dados relacional com restrições e integridade ativadas)
- **HTML5, CSS3 & JavaScript (Fetch API)** (Interface moderna e interativa em tempo real)

---

## ⚙️ Como Executar o Projeto

### 1. Pré-requisitos
Certifique-se de ter o **Python** instalado.

### 2. Clonar o repositório
```bash
git clone [https://github.com/SEU-USUARIO/ecommerce-sql-analytics.git](https://github.com/SEU-USUARIO/ecommerce-sql-analytics.git)
cd ecommerce-sql-analytics