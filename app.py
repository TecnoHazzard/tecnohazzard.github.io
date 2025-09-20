import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'clave_super_secreta_123')  # Mejor usar variable entorno


def get_db_connection():
    """Helper para obtener conexión a la base y cerrarla automáticamente"""
    conn = sqlite3.connect("clientes.db")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with sqlite3.connect("clientes.db") as conn:
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT,
                nombre TEXT,
                modelo TEXT,
                problema TEXT,
                repuesto REAL,
                total REAL,
                sena REAL DEFAULT 0,
                garantia INTEGER DEFAULT 0,
                telefono TEXT
            )
        """)
        conn.commit()


def login_requerido(func):
    """Decorator para proteger rutas que requieran login"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'usuario' not in session:
            flash("Debe iniciar sesión para acceder a esta página.", "error")
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    return wrapper


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form.get('username', '').strip()
        clave = request.form.get('password', '').strip()

        # Validar campos no vacíos
        if not usuario or not clave:
            flash("Por favor ingrese usuario y contraseña.", "error")
            return redirect(url_for('login'))

        # Usuario fijo (se puede mejorar para DB y hash)
        if usuario == 'admin' and clave == '1234':
            session['usuario'] = usuario
            flash("Inicio de sesión exitoso.", "success")
            return redirect(url_for('index'))
        else:
            flash('Credenciales incorrectas.', 'error')
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
@login_requerido
def logout():
    session.pop('usuario', None)
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for('login'))


@app.route("/", methods=["GET", "POST"])
@login_requerido
def index():
    if request.method == "POST":
        # Validación y captura de formulario
        fecha = request.form.get("fecha", "").strip()
        nombre = request.form.get("nombre", "").strip()
        modelo = request.form.get("modelo", "").strip()
        problema = request.form.get("problema", "").strip()
        telefono = request.form.get("telefono", "").strip()

        # Validar campos obligatorios
        if not fecha or not nombre or not modelo or not problema or not telefono:
            flash("Todos los campos son obligatorios excepto 'Seña' y 'Garantía'.", "error")
            return redirect(url_for("index"))

        # Validar y convertir campos numéricos
        try:
            repuesto = float(request.form.get("repuesto", "0").strip())
            total = float(request.form.get("total", "0").strip())
            sena_str = request.form.get("sena", "0").strip()
            sena = float(sena_str) if sena_str else 0.0
        except ValueError:
            flash("Los campos Repuesto, Total y Seña deben ser números válidos.", "error")
            return redirect(url_for("index"))

        garantia = 1 if request.form.get("garantia") == "1" else 0

        try:
            with sqlite3.connect("clientes.db") as conn:
                c = conn.cursor()
                c.execute("""
                    INSERT INTO clientes 
                    (fecha, nombre, modelo, problema, repuesto, total, sena, garantia, telefono) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (fecha, nombre, modelo, problema, repuesto, total, sena, garantia, telefono))
                conn.commit()
            flash("Registro creado correctamente.", "success")
        except Exception as e:
            flash(f"Error al guardar el registro: {e}", "error")

        return redirect(url_for("index"))

    # GET: mostrar registros
    try:
        with sqlite3.connect("clientes.db") as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM clientes")
            clientes_raw = c.fetchall()
    except Exception as e:
        flash(f"Error al cargar registros: {e}", "error")
        clientes_raw = []

    clientes = []
    for cliente in clientes_raw:
        (id, fecha, nombre, modelo, problema, repuesto, total, sena, garantia, telefono) = cliente
        try:
            fecha_dt = datetime.strptime(fecha, "%Y-%m-%d")
            dias = (datetime.now() - fecha_dt).days
            en_garantia = garantia == 1 or dias <= 7
        except:
            en_garantia = False

        clientes.append((
            id, fecha, nombre, modelo, problema, repuesto, total, sena, garantia, telefono, en_garantia
        ))

    return render_template("index.html", clientes=clientes)


@app.route("/delete/<int:id>", methods=["POST"])
@login_requerido
def delete(id):
    try:
        with sqlite3.connect("clientes.db") as conn:
            c = conn.cursor()
            c.execute("DELETE FROM clientes WHERE id = ?", (id,))
            conn.commit()
        flash("Registro eliminado correctamente.", "success")
    except Exception as e:
        flash(f"Error al eliminar el registro: {e}", "error")
    return redirect(url_for("index"))


@app.route("/editar", methods=["POST"])
@login_requerido
def editar():
    id = request.form.get("id")
    fecha = request.form.get("fecha", "").strip()
    nombre = request.form.get("nombre", "").strip()
    modelo = request.form.get("modelo", "").strip()
    problema = request.form.get("problema", "").strip()
    telefono = request.form.get("telefono", "").strip()

    # Validar campos obligatorios
    if not id or not fecha or not nombre or not modelo or not problema or not telefono:
        flash("Todos los campos son obligatorios para editar.", "error")
        return redirect(url_for("index"))

    try:
        repuesto = float(request.form.get("repuesto", "0").strip())
        total = float(request.form.get("total", "0").strip())
        sena_str = request.form.get("sena", "0").strip()
        sena = float(sena_str) if sena_str else 0.0
    except ValueError:
        flash("Los campos Repuesto, Total y Seña deben ser números válidos.", "error")
        return redirect(url_for("index"))

    garantia = 1 if request.form.get("garantia") == "1" else 0

    try:
        with sqlite3.connect("clientes.db") as conn:
            c = conn.cursor()
            c.execute("""
                UPDATE clientes 
                SET fecha=?, nombre=?, modelo=?, problema=?, repuesto=?, total=?, sena=?, garantia=?, telefono=? 
                WHERE id=?
            """, (fecha, nombre, modelo, problema, repuesto, total, sena, garantia, telefono, id))
            conn.commit()
        flash("Registro actualizado correctamente.", "success")
    except Exception as e:
        flash(f"Error al actualizar el registro: {e}", "error")

    return redirect(url_for("index"))


@app.route("/ganancias")
@login_requerido
def ganancias():
    try:
        with sqlite3.connect("clientes.db") as conn:
            c = conn.cursor()
            c.execute("""
                SELECT id, fecha, nombre, modelo, problema, repuesto, total, sena, garantia, telefono 
                FROM clientes
            """)
            rows = c.fetchall()
    except Exception as e:
        flash(f"Error al cargar ganancias: {e}", "error")
        rows = []

    ganancias = []
    suma_total_ganancia = 0.0

    for row in rows:
        repuesto = row[5] or 0.0
        total = row[6] or 0.0
        sena = row[7] or 0.0
        garantia = row[8] or 0
        telefono = row[9]
        ganancia = total - repuesto
        suma_total_ganancia += ganancia

        ganancias.append({
            'id': row[0],
            'fecha': row[1],
            'nombre': row[2],
            'modelo': row[3],
            'problema': row[4],
            'repuesto': repuesto,
            'total': total,
            'sena': sena,
            'garantia': garantia,
            'telefono': telefono,
            'ganancia': ganancia
        })

    return render_template("ganancias.html", ganancias=ganancias, suma_total=suma_total_ganancia)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
