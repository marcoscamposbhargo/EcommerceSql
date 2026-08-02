import sqlite3
import os
from flask import Flask, render_template_string, jsonify, request

app = Flask(__name__)
DB_NAME = "ecommerce.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()

    # 1. Categorias
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    ''')

    # 2. Produtos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL,
            category_id INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
    ''')

    # 3. Clientes
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL
        )
    ''')

    # 4. Pedidos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Concluído',
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    ''')

    # 5. Itens do Pedido (Relação N:N)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')

    # Dados Iniciais se o banco estiver vazio
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO categories (name) VALUES (?)", [('Eletrônicos',), ('Roupas',), ('Casa & Cozinha',)])
        
        cursor.executemany("INSERT INTO products (name, price, stock, category_id) VALUES (?, ?, ?, ?)", [
            ('Smartphone X', 2500.00, 15, 1),
            ('Notebook Gamer', 6000.00, 3, 1),
            ('Camiseta Básica', 49.90, 50, 2),
            ('Tênis Esportivo', 250.00, 8, 2),
            ('Cafeteira Elétrica', 180.00, 4, 3)
        ])

        cursor.executemany("INSERT INTO customers (name, email) VALUES (?, ?)", [
            ('Ana Souza', 'ana@email.com'),
            ('Carlos Lima', 'carlos@email.com')
        ])

        cursor.executemany("INSERT INTO orders (customer_id, status) VALUES (?, ?)", [(1, 'Concluído'), (2, 'Concluído')])

        cursor.executemany("INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)", [
            (1, 1, 1, 2500.00),
            (1, 3, 2, 49.90),
            (2, 2, 1, 6000.00),
            (2, 5, 1, 180.00)
        ])
        conn.commit()

    conn.close()

init_db()

# --- CONSULTAS SQL ANALÍTICAS ---

def get_financial_summary():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            COUNT(DISTINCT o.id) as total_orders,
            SUM(oi.quantity * oi.unit_price) as total_revenue,
            AVG(oi.quantity * oi.unit_price) as avg_ticket
        FROM orders o
        JOIN order_items oi ON o.id = oi.order_id
    ''')
    row = cursor.fetchone()
    conn.close()
    return {
        "total_orders": row[0] or 0,
        "total_revenue": round(row[1] or 0.0, 2),
        "avg_ticket": round(row[2] or 0.0, 2)
    }

def get_best_sellers():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            p.name, 
            c.name as category,
            SUM(oi.quantity) as total_sold,
            SUM(oi.quantity * oi.unit_price) as total_earned
        FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        JOIN categories c ON p.category_id = c.id
        GROUP BY p.id
        ORDER BY total_sold DESC
    ''')
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_low_stock():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT p.name, p.stock, c.name as category
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.stock <= 10
        ORDER BY p.stock ASC
    ''')
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


# --- ROTAS DE CRUD (Categorias e Produtos) ---

@app.route('/api/categories', methods=['GET', 'POST'])
def api_categories():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        name = data.get('name')
        if name:
            cursor.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            return jsonify({"status": "created"})
        conn.close()
        return jsonify({"error": "Nome inválido"}), 400

    cursor.execute("SELECT * FROM categories")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route('/api/products', methods=['GET', 'POST'])
def api_products():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        cursor.execute('''
            INSERT INTO products (name, price, stock, category_id) 
            VALUES (?, ?, ?, ?)
        ''', (data['name'], data['price'], data['stock'], data['category_id']))
        conn.commit()
        conn.close()
        return jsonify({"status": "created"})

    cursor.execute('''
        SELECT p.id, p.name, p.price, p.stock, p.category_id, c.name as category_name
        FROM products p
        JOIN categories c ON p.category_id = c.id
        ORDER BY p.id DESC
    ''')
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route('/api/products/<int:id>', methods=['PUT', 'DELETE'])
def api_modify_product(id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    if request.method == 'PUT':
        data = request.json
        cursor.execute('''
            UPDATE products 
            SET name = ?, price = ?, stock = ?, category_id = ? 
            WHERE id = ?
        ''', (data['name'], data['price'], data['stock'], data['category_id'], id))
        conn.commit()
        conn.close()
        return jsonify({"status": "updated"})

    if request.method == 'DELETE':
        cursor.execute('DELETE FROM products WHERE id = ?', (id,))
        conn.commit()
        conn.close()
        return jsonify({"status": "deleted"})


# --- INTERFACE WEB COMPLETA ---

HTML_PAGE = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <title>E-commerce Analytics & CRUD</title>
    <style>
        :root { --bg: #0f172a; --card: #1e293b; --text: #f8fafc; --accent: #3b82f6; --border: #334155; --danger: #ef4444; --success: #10b981; }
        body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); padding: 30px; margin: 0; }
        h1 { margin-bottom: 5px; color: #60a5fa; }
        p.subtitle { color: #94a3b8; margin-bottom: 25px; }
        .grid-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-bottom: 30px; }
        .card { background: var(--card); border: 1px solid var(--border); padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.2); }
        .card h3 { font-size: 0.85rem; color: #94a3b8; text-transform: uppercase; margin-bottom: 8px; }
        .card .value { font-size: 1.8rem; font-weight: 700; color: #fff; }
        .section-box { background: var(--card); border: 1px solid var(--border); padding: 20px; border-radius: 12px; margin-bottom: 20px; }
        h2 { font-size: 1.1rem; margin-bottom: 15px; border-bottom: 1px solid var(--border); padding-bottom: 8px; display: flex; justify-content: space-between; align-items: center; }
        table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid var(--border); }
        th { color: #94a3b8; font-weight: 600; }
        .alert { color: #f87171; font-weight: bold; }
        .btn { background: var(--accent); color: white; border: none; padding: 6px 12px; border-radius: 6px; cursor: pointer; font-weight: 600; font-size: 0.8rem; }
        .btn:hover { opacity: 0.9; }
        .btn-danger { background: var(--danger); }
        .form-inline { display: flex; gap: 10px; margin-bottom: 15px; flex-wrap: wrap; align-items: center; }
        .form-inline input, .form-inline select { padding: 8px; background: #0f172a; border: 1px solid var(--border); color: #fff; border-radius: 6px; font-size: 0.9rem; }
    </style>
</head>
<body>
    <h1>🛒 E-commerce SQL Analytics & Estoque</h1>
    <p class="subtitle">Sistema Relacional com SQL Avançado e Gestão Completa</p>

    <!-- Cards Financeiros -->
    <div class="grid-cards">
        <div class="card">
            <h3>Faturamento Total</h3>
            <div class="value">R$ {{ fin.total_revenue }}</div>
        </div>
        <div class="card">
            <h3>Total de Pedidos</h3>
            <div class="value">{{ fin.total_orders }}</div>
        </div>
        <div class="card">
            <h3>Ticket Médio</h3>
            <div class="value">R$ {{ fin.avg_ticket }}</div>
        </div>
    </div>

    <!-- Adicionar Nova Categoria -->
    <div class="section-box">
        <h2>📁 Cadastrar Nova Categoria</h2>
        <div class="form-inline">
            <input type="text" id="catName" placeholder="Nome da Categoria (Ex: Esportes)">
            <button class="btn" onclick="saveCategory()">➕ Criar Categoria</button>
        </div>
    </div>

    <!-- CRUD de Produtos -->
    <div class="section-box">
        <h2>📦 Gestão de Produtos (Estoque)</h2>
        <div class="form-inline">
            <input type="hidden" id="prodId">
            <input type="text" id="prodName" placeholder="Nome do Produto">
            <input type="number" step="0.01" id="prodPrice" placeholder="Preço (R$)">
            <input type="number" id="prodStock" placeholder="Estoque">
            <select id="prodCategory">
                <!-- Preenchido via JS -->
            </select>
            <button class="btn" onclick="saveProduct()" id="saveBtn">➕ Adicionar Produto</button>
            <button class="btn btn-danger" onclick="resetForm()" id="cancelBtn" style="display:none;">Cancelar</button>
        </div>

        <table>
            <thead>
                <tr><th>ID</th><th>Produto</th><th>Categoria</th><th>Preço</th><th>Estoque</th><th>Ações</th></tr>
            </thead>
            <tbody id="productTableBody">
                <!-- Preenchido via JS -->
            </tbody>
        </table>
    </div>

    <!-- Produtos Mais Vendidos -->
    <div class="section-box">
        <h2>🔥 Produtos Mais Vendidos (SQL GROUP BY)</h2>
        <table>
            <tr><th>Produto</th><th>Categoria</th><th>Qtd. Vendida</th><th>Total Arrecadado</th></tr>
            {% for p in best_sellers %}
            <tr>
                <td>{{ p.name }}</td>
                <td>{{ p.category }}</td>
                <td>{{ p.total_sold }} un.</td>
                <td>R$ {{ "%.2f"|format(p.total_earned) }}</td>
            </tr>
            {% endfor %}
        </table>
    </div>

    <!-- Alerta de Estoque Baixo -->
    <div class="section-box">
        <h2>⚠️ Alerta de Estoque Baixo (<= 10 unidades)</h2>
        <table>
            <tr><th>Produto</th><th>Categoria</th><th>Estoque Atual</th></tr>
            {% for s in low_stock %}
            <tr>
                <td>{{ s.name }}</td>
                <td>{{ s.category }}</td>
                <td class="alert">{{ s.stock }} un.</td>
            </tr>
            {% endfor %}
        </table>
    </div>

    <script>
        async function loadCategories() {
            const res = await fetch('/api/categories');
            const categories = await res.json();
            const select = document.getElementById('prodCategory');
            select.innerHTML = '<option value="">Selecione a Categoria</option>';
            categories.forEach(c => {
                select.innerHTML += `<option value="${c.id}">${c.name}</option>`;
            });
        }

        async function saveCategory() {
            const name = document.getElementById('catName').value.trim();
            if (!name) {
                alert('Digite o nome da categoria!');
                return;
            }

            await fetch('/api/categories', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name })
            });

            document.getElementById('catName').value = '';
            loadCategories();
            alert('Categoria cadastrada com sucesso!');
        }

        async function loadProducts() {
            const res = await fetch('/api/products');
            const products = await res.json();
            const tbody = document.getElementById('productTableBody');
            tbody.innerHTML = '';

            products.forEach(p => {
                tbody.innerHTML += `
                    <tr>
                        <td>#${p.id}</td>
                        <td>${p.name}</td>
                        <td>${p.category_name}</td>
                        <td>R$ ${p.price.toFixed(2)}</td>
                        <td class="${p.stock <= 10 ? 'alert' : ''}">${p.stock} un.</td>
                        <td>
                            <button class="btn" onclick="editProduct(${p.id}, '${p.name}', ${p.price}, ${p.stock}, ${p.category_id})">✏️ Editar</button>
                            <button class="btn btn-danger" onclick="deleteProduct(${p.id})">🗑️ Excluir</button>
                        </td>
                    </tr>
                `;
            });
        }

        async function saveProduct() {
            const id = document.getElementById('prodId').value;
            const name = document.getElementById('prodName').value;
            const price = parseFloat(document.getElementById('prodPrice').value);
            const stock = parseInt(document.getElementById('prodStock').value);
            const category_id = parseInt(document.getElementById('prodCategory').value);

            if (!name || isNaN(price) || isNaN(stock) || !category_id) {
                alert('Preencha todos os campos do produto!');
                return;
            }

            const url = id ? `/api/products/${id}` : '/api/products';
            const method = id ? 'PUT' : 'POST';

            await fetch(url, {
                method: method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, price, stock, category_id })
            });

            resetForm();
            loadProducts();
            location.reload();
        }

        function editProduct(id, name, price, stock, category_id) {
            document.getElementById('prodId').value = id;
            document.getElementById('prodName').value = name;
            document.getElementById('prodPrice').value = price;
            document.getElementById('prodStock').value = stock;
            document.getElementById('prodCategory').value = category_id;
            
            document.getElementById('saveBtn').innerText = '💾 Salvar Alterações';
            document.getElementById('cancelBtn').style.display = 'inline-block';
        }

        async function deleteProduct(id) {
            if (!confirm('Deseja excluir este produto?')) return;
            await fetch(`/api/products/${id}`, { method: 'DELETE' });
            loadProducts();
            location.reload();
        }

        function resetForm() {
            document.getElementById('prodId').value = '';
            document.getElementById('prodName').value = '';
            document.getElementById('prodPrice').value = '';
            document.getElementById('prodStock').value = '';
            document.getElementById('prodCategory').value = '';
            
            document.getElementById('saveBtn').innerText = '➕ Adicionar Produto';
            document.getElementById('cancelBtn').style.display = 'none';
        }

        loadCategories();
        loadProducts();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    fin = get_financial_summary()
    best_sellers = get_best_sellers()
    low_stock = get_low_stock()
    return render_template_string(HTML_PAGE, fin=fin, best_sellers=best_sellers, low_stock=low_stock)

if __name__ == '__main__':
    app.run(port=5000, debug=True)