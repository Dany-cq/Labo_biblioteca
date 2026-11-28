import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from werkzeug.security import check_password_hash

load_dotenv(override=True)

app = Flask(__name__)

app.config['MYSQL_HOST'] = os.environ['DB_HOST']
app.config['MYSQL_USER']= os.environ['DB_USER']
app.config['MYSQL_PASSWORD'] = os.environ['DB_PASSWORD']
app.config['MYSQL_DB'] = os.environ['DB_NAME']
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
app.config['JWT_SECRET_KEY'] = os.environ['JWT_SECRET']

mysql = MySQL(app)
jwt = JWTManager(app)

ESTUDIANTE = "DANIELA MARIAN CRUZ QUIROZ"
CARNET = "12863897"

def con_datos(contenido, codigo=200):
    contenido["estudiante"] = ESTUDIANTE
    contenido["carnet"] = CARNET
    return jsonify(contenido), codigo

@jwt.unauthorized_loader
def sin_token(motivo):
    return con_datos({"error": "Falta el token de autorizacion", "detalle": motivo}, 401)

@jwt.invalid_token_loader
def token_invalido(motivo):
    return con_datos({"error": "Token invalido", "detalle": motivo}, 422)

@jwt.expired_token_loader
def token_vencido(cabecera, datos):
    return con_datos({"error": "Token vencido"}, 401)

@app.route('/login', methods = ['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    cursor = mysql.connection.cursor()
    sql = "SELECT * FROM usuario WHERE username = %s"
    cursor.execute(sql, (username,))
    usuario = cursor.fetchone()
    cursor.close()

    if usuario and check_password_hash(usuario['password_hash'], password):
        token = create_access_token(identity=str(usuario['id_usuario']))
        return con_datos({"mensaje": "Inicio de sesion correcto", "usuario": username, "access_token": token}, 200)
    return con_datos({"error": "Credenciales inválidas"}, 401)

@app.context_processor
def datos_para_plantillas():
    return {"estudiante": ESTUDIANTE, "carnet": CARNET}

@app.route('/')
def bienvenida():
    return render_template('inicio.html')

@app.route('/libros')
def pagina_libros():
    return render_template('lista_libros.html')

@app.route('/registrar-libro')
def pagina_registrar():
    return render_template('registrar_libro.html')

@app.route('/buscar-libro')
def pagina_buscar():
    return render_template('buscar_libro.html')

@app.route('/modificar-libro/<int:id>')
def pagina_modificar(id):
    return render_template('modificar_libro.html', id=id)

@app.route('/prestamos')
def pagina_prestamos():
    return render_template('prestamo.html')

@app.route('/api')
def estado_api():
    return con_datos({"mensaje":"API Biblioteca funcionando"})

@app.route('/api/libros', methods=['GET'])
def listar_libros():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM libros")
    libros = cursor.fetchall()
    cursor.close()
    return jsonify(libros)

@app.route('/api/libros/<int:id>', methods=['GET'])
def listar_libro(id):
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM libros WHERE id = %s", (id,))
    libro = cursor.fetchone()
    cursor.close()
    if libro:
        return jsonify(libro)
    else:
        return jsonify({"mensaje": "Libro no encontrado"}), 404

@app.route('/api/libros', methods=['POST'])
@jwt_required() 
def registrar_libro():
    datos = request.get_json(silent = True)
    titulo = datos.get('titulo')
    autor = datos.get('autor')
    stock = datos.get('stock')

    cursor = mysql.connection.cursor()
    sql = "INSERT INTO libros (titulo, autor, stock) VALUES (%s, %s, %s)"
    cursor.execute(sql, (titulo, autor, stock))
    mysql.connection.commit()
    cursor.close()

    return con_datos({"mensaje": "Libro registrado exitosamente", "titulo": titulo, "autor": autor, "stock": stock}, 201)

@app.route('/api/prestamos', methods=['GET'])
def listar_prestamos():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM prestamos")
    prestamos = cursor.fetchall()
    cursor.close()
    return jsonify(prestamos)

@app.route('/api/prestamos/<int:id>', methods=['GET'])
def listar_prestamo(id):
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM prestamos WHERE id = %s", (id,))
    prestamo = cursor.fetchone()
    cursor.close()

    if prestamo:
        return jsonify(prestamo)
    else:
        return jsonify({"mensaje": "Prestamo no encontrado"}), 404

@app.route('/api/prestamos', methods=['POST'])
def registrar_prestamo():
    datos = request.get_json(silent = True)
    libro_id = datos.get('libro_id')
    estudiante = datos.get('estudiante')
    fecha_prestamo = datos.get('fecha_prestamo')
    estado = datos.get('estado', 'pendiente')
    fecha_devolucion = datos.get('fecha_devolucion')  

    cursor = mysql.connection.cursor()
    sql = """INSERT INTO prestamos (libro_id, estudiante, fecha_prestamo, estado, fecha_devolucion)
             VALUES (%s, %s, %s, %s, %s)"""
    cursor.execute(sql, (libro_id, estudiante, fecha_prestamo, estado, fecha_devolucion))
    mysql.connection.commit()
    cursor.close()

    return jsonify({"mensaje": "Prestamo registrado exitosamente"}), 201

@app.route('/api/libros/<int:id>', methods = ['PUT'])
def modificar_libro(id):
    datos = request.get_json(silent=True)
    titulo = datos.get('titulo')
    autor = datos.get('autor')
    stock = datos.get('stock')

    cursor = mysql.connection.cursor()
    sql = "UPDATE libros SET titulo = %s, autor = %s, stock = %s WHERE id = %s"
    cursor.execute(sql, (titulo, autor, stock, id))
    mysql.connection.commit()
    cursor.close()

    return jsonify({"mensaje": "Libro modificado exitosamente", "id": id}), 200

@app.route('/api/libros/<int:id>', methods = ['DELETE'])
def eliminar_libro(id):
    cursor = mysql.connection.cursor()
    sql = "SELECT count(*) FROM prestamos WHERE libro_id = %s"
    cursor.execute(sql, (id,))

    resultado = cursor.fetchone()
    total = resultado['count(*)']
    if total > 0:
        cursor.close()
        return jsonify({"error": "No se puede eliminar el libro, tiene prestamos asociados"}), 400

    sql = "DELETE FROM libros WHERE id = %s"
    cursor.execute(sql, (id,))
    mysql.connection.commit()
    cursor.close()

    return jsonify({"mensaje": "Libro eliminado exitosamente", "id": id}), 200

@app.route('/api/prestamos/<int:id>', methods = ['PATCH'])
def devolver_prestamos(id):
    cursor = mysql.connection.cursor();

    sql="SELECT libro_id FROM prestamos WHERE id = %s"
    cursor.execute(sql,(id,))
    prestamo_inicial = cursor.fetchone()
    libro_id = prestamo_inicial['libro_id']

    sql = "SELECT id FROM libros WHERE id = %s FOR UPDATE"
    cursor.execute(sql,(libro_id,))

    sql = "SELECT estado FROM prestamos WHERE id = %s FOR UPDATE"
    cursor.execute(sql,(id,))

    prestamo = cursor.fetchone()

    if prestamo['estado'] == 'devuelto':
        mysql.connection.rollback()
        return jsonify({"error":"Pretamos ya devuelto"}),409

    sql = "UPDATE prestamos SET estado = 'devuelto', fecha_devolucion = NOW() WHERE id = %s "
    cursor.execute(sql, (id,))

    sql = "UPDATE libros SET stock = stock + 1 WHERE id = %s"
    cursor.execute(sql,(libro_id,))
    mysql.connection.commit()
    cursor.close()

    return jsonify({"mensaje":"Devolucion registrada correctamente", "id":id}),200 

if __name__ == '__main__':
    app.run(debug=True)