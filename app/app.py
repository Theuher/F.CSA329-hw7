import json
from flask import request, Flask
from sqlalchemy import text
from flask_sqlalchemy import SQLAlchemy
from http import HTTPStatus
from initialise import Initialise

# Create Flask app & DB (via Initialise helper)
app = Flask(__name__)
init = Initialise()
app = init.db(app)
db = SQLAlchemy(app)

# Simple demo routes
@app.route('/')
def home():
    return 'This is the home page'

@app.route('/hello')
def hello():
    return 'Hello'

# HATEOAS helper (URLs assume port 5001)
def hateoas(id):
    base = 'http://127.0.0.1:5001'
    return [
        {"rel": "self", "resource": f"{base}/v1/users/{id}", "method": "GET"},
        {"rel": "update", "resource": f"{base}/v1/users/{id}", "method": "PATCH"},
        {"rel": "delete", "resource": f"{base}/v1/users/{id}", "method": "DELETE"},
    ]

# ========== v1 RAW-SQL ENDPOINTS ==========
@app.route('/v1/users', methods=['POST'])
def post_user_details():
    try:
        data = request.get_json()
        sql = text('INSERT INTO users (name, surname, identity_number) values (:name, :surname, :id_num)')
        result = db.engine.execute(sql, name=data['name'], surname=data['surname'], id_num=data['identity_number'])
        return json.dumps({"id": int(result.lastrowid), "links": hateoas(int(result.lastrowid))}), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed. ' + str(e)), HTTPStatus.NOT_FOUND

@app.route('/v1/users/<user_id>', methods=['GET'])
def get_user_details(user_id):
    try:
        sql = text('SELECT * FROM users WHERE id=:id_num')
        result = db.engine.execute(sql, id_num=user_id).fetchone()
        return json.dumps({
            "name": result.name,
            "surname": result.surname,
            "identity_number": result.identity_number,
            "links": hateoas(user_id)
        }), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed. ' + str(e)), HTTPStatus.NOT_FOUND

@app.route('/v1/users/<user_id>', methods=['PATCH'])
def patch_user_details(user_id):
    try:
        data = request.get_json()
        set_parts = []
        params = {"id_num": user_id}
        for k, v in data.items():
            set_parts.append(f"{k} = :{k}")
            params[k] = v
        set_clause = ", ".join(set_parts)
        sql = text(f'UPDATE users SET {set_clause} WHERE id = :id_num')
        db.engine.execute(sql, **params)
        return json.dumps({"id": int(user_id), "links": hateoas(int(user_id))}), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed. ' + str(e)), HTTPStatus.NOT_FOUND

@app.route('/v1/users/<user_id>', methods=['DELETE'])
def delete_user_details(user_id):
    try:
        sql = text('DELETE FROM users WHERE id=:id_num')
        db.engine.execute(sql, id_num=user_id)
        return json.dumps('Deleted'), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed. ' + str(e)), HTTPStatus.NOT_FOUND

# ========== v2 ORM ENDPOINTS ==========
class Users(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128))
    surname = db.Column(db.String(128))
    identity_number = db.Column(db.Integer())

@app.route('/v2/users/<user_id>', methods=['GET'])
def get_user_details_orm(user_id):
    try:
        result = db.session.query(Users).filter_by(id=user_id).first()
        return json.dumps({
            "name": result.name,
            "surname": result.surname,
            "identity_number": result.identity_number,
            "links": hateoas(user_id)
        }), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed to retrieve record. ' + str(e)), HTTPStatus.NOT_FOUND

@app.route('/v2/users', methods=['POST'])
def post_user_details_orm():
    try:
        data = request.get_json()
        user = Users(name=data['name'], surname=data['surname'], identity_number=data['identity_number'])
        db.session.add(user)
        db.session.commit()
        return json.dumps({"id": int(user.id), "links": hateoas(int(user.id))}), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed to add record. ' + str(e)), HTTPStatus.NOT_FOUND

@app.route('/v2/users/<user_id>', methods=['PATCH'])
def patch_user_details_orm(user_id):
    try:
        data = request.get_json()
        db.session.query(Users).filter_by(id=user_id).update(data)
        db.session.commit()
        return json.dumps({"id": int(user_id), "links": hateoas(int(user_id))}), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed to update record. ' + str(e)), HTTPStatus.NOT_FOUND

@app.route('/v2/users/<user_id>', methods=['DELETE'])
def delete_user_details_orm(user_id):
    try:
        user = db.session.query(Users).filter_by(id=user_id).first()
        db.session.delete(user)
        db.session.commit()
        return json.dumps('Deleted'), HTTPStatus.OK
    except Exception as e:
        return json.dumps('Failed. ' + str(e)), HTTPStatus.NOT_FOUND

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
