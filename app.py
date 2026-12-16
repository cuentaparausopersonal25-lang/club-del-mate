import os
import secrets
from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-secret-key")
database_url = os.environ.get("DATABASE_URL", "sqlite:///club_del_mate.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "false").lower() == "true"

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Iniciá sesión para continuar."
login_manager.login_message_category = "info"
csrf = CSRFProtect(app)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(24), unique=True, nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    bio = db.Column(db.String(240), default="")
    role = db.Column(db.String(20), default="member", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posts = db.relationship("Post", backref="author", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_hidden = db.Column(db.Boolean, default=False, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    comments = db.relationship("Comment", backref="post", cascade="all, delete-orphan", lazy=True)
    reactions = db.relationship("PostReaction", backref="post", cascade="all, delete-orphan", lazy=True)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)
    author = db.relationship("User")

class QuizAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)


class ChallengeEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    challenge_key = db.Column(db.String(80), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    points = db.Column(db.Integer, nullable=False, default=20)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("challenge_key", "user_id", name="uq_challenge_user"),)

class PostReaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("post_id", "user_id", name="uq_post_reaction_user"),)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    actor_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    message = db.Column(db.String(220), nullable=False)
    target_url = db.Column(db.String(300), nullable=False, default="/")
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    actor = db.relationship("User", foreign_keys=[actor_id])

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_globals():
    return {"today_year": date.today().year, "unread_notifications": Notification.query.filter_by(user_id=current_user.id, is_read=False).count() if current_user.is_authenticated else 0}

@app.route("/")
def inicio():
    posts = Post.query.filter_by(is_hidden=False).order_by(Post.created_at.desc()).limit(4).all()
    stats = {
        "members": User.query.count(),
        "posts": Post.query.filter_by(is_hidden=False).count(),
        "quizzes": QuizAttempt.query.count()
    }
    return render_template("index.html", posts=posts, stats=stats)

@app.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("inicio"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3 or len(username) > 24:
            flash("El nombre de usuario debe tener entre 3 y 24 caracteres.", "error")
        elif not email or len(email) > 160 or "@" not in email:
            flash("Ingresá un correo válido.", "error")
        elif len(password) < 8:
            flash("La contraseña debe tener al menos 8 caracteres.", "error")
        elif User.query.filter(or_(User.username.ilike(username), User.email == email)).first():
            flash("Ese usuario o correo ya está registrado.", "error")
        else:
            user = User(username=username, email=email, role="member")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("¡Bienvenido al Club del Mate!", "success")
            return redirect(url_for("inicio"))
    return render_template("auth.html", mode="register")

@app.route("/ingresar", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("inicio"))
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter(or_(User.email == identity.lower(), User.username.ilike(identity))).first()
        if user and user.check_password(password):
            login_user(user, remember=bool(request.form.get("remember")))
            flash("¡Qué bueno verte de nuevo!", "success")
            next_url = request.args.get("next", "")
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("inicio"))
        flash("Usuario/correo o contraseña incorrectos.", "error")
    return render_template("auth.html", mode="login")

@app.route("/admin/activar", methods=["GET", "POST"])
@login_required
def activar_admin():
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    setup_token = os.environ.get("ADMIN_SETUP_TOKEN", "")
    if not admin_email or not setup_token or current_user.email != admin_email:
        abort(403)
    if request.method == "POST":
        supplied = request.form.get("setup_token", "")
        if secrets.compare_digest(supplied, setup_token):
            current_user.role = "admin"
            db.session.commit()
            flash("¡Cuenta administradora activada!", "success")
            return redirect(url_for("admin"))
        flash("La clave de activación no es correcta.", "error")
    return render_template("admin_setup.html")

@app.route("/salir", methods=["POST"])
@login_required
def salir():
    logout_user()
    flash("Cerraste sesión correctamente.", "success")
    return redirect(url_for("inicio"))

@app.route("/comunidad")
def comunidad():
    page = request.args.get("page", 1, type=int)
    posts = Post.query.filter_by(is_hidden=False).order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("community.html", posts=posts)

@app.route("/publicar", methods=["GET", "POST"])
@login_required
def publicar():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if not title or len(title) > 100 or len(body) < 3 or len(body) > 5000:
            flash("Revisá el título (máx. 100) y el texto (3 a 5000 caracteres).", "error")
        else:
            post = Post(title=title, body=body, author=current_user)
            db.session.add(post)
            db.session.commit()
            flash("¡Tu publicación ya está en la ronda!", "success")
            return redirect(url_for("post_detail", post_id=post.id))
    return render_template("new_post.html")

@app.route("/p/<int:post_id>", methods=["GET", "POST"])
def post_detail(post_id):
    post = db.get_or_404(Post, post_id)
    if post.is_hidden and (not current_user.is_authenticated or current_user.role != "admin"):
        abort(404)
    if request.method == "POST":
        if not current_user.is_authenticated:
            return redirect(url_for("login"))
        body = request.form.get("body", "").strip()
        if not body or len(body) > 1000:
            flash("El comentario debe tener entre 1 y 1000 caracteres.", "error")
        else:
            db.session.add(Comment(body=body, author=current_user, post=post))
            if post.user_id != current_user.id:
                db.session.add(Notification(user_id=post.user_id, actor_id=current_user.id, message=f"@{current_user.username} comentó tu publicación «{post.title[:70]}».", target_url=url_for("post_detail", post_id=post.id)))
            db.session.commit()
            flash("Comentario publicado.", "success")
            return redirect(url_for("post_detail", post_id=post.id))
    return render_template("post.html", post=post)

@app.route("/u/<string:username>")
def perfil(username):
    user = User.query.filter_by(username=username).first_or_404()
    posts = Post.query.filter_by(user_id=user.id, is_hidden=False).order_by(Post.created_at.desc()).limit(20).all()
    return render_template("profile.html", profile=user, posts=posts)

@app.route("/juegos", methods=["GET", "POST"])
def juegos():
    questions = [
        {"q": "¿De qué planta proviene la yerba mate?", "options": ["Del cafeto", "De Ilex paraguariensis", "Del té verde"], "correct": 1, "why": "La yerba mate se obtiene de Ilex paraguariensis."},
        {"q": "¿Conviene usar agua hirviendo?", "options": ["Sí, siempre", "No, es mejor evitarla", "Solo en verano"], "correct": 1, "why": "El agua demasiado caliente puede quemar y afectar el sabor."},
        {"q": "¿Qué se usa para tomar mate?", "options": ["Una bombilla", "Un tenedor", "Una cuchara"], "correct": 0, "why": "La bombilla filtra la infusión al beber."},
        {"q": "¿Qué representa compartir una ronda?", "options": ["Una competencia", "Un momento de encuentro", "Una receta"], "correct": 1, "why": "El mate es una costumbre social y de encuentro."},
        {"q": "¿Cuál es un material tradicional para el mate?", "options": ["Calabaza", "Papel común", "Tela"], "correct": 0, "why": "La calabaza es uno de los materiales tradicionales."},
        {"q": "¿Qué es el tereré?", "options": ["Mate con agua fría", "Una bombilla especial", "Una yerba distinta"], "correct": 0, "why": "El tereré es una preparación fría, muy popular en Paraguay."},
        {"q": "¿Qué conviene hacer con la bombilla?", "options": ["Moverla en cada cebada", "Dejarla quieta", "Sacarla siempre"], "correct": 1, "why": "Dejarla quieta ayuda a que la yerba no se tape."}
    ]
    if request.method == "POST":
        score = request.form.get("score", type=int)
        total = request.form.get("total", type=int)
        if score is not None and total == len(questions) and 0 <= score <= total:
            db.session.add(QuizAttempt(score=score, total=total, user_id=current_user.id if current_user.is_authenticated else None))
            db.session.commit()
            flash(f"Resultado guardado: {score}/{total}. ¡Gracias por jugar!", "success")
        return redirect(url_for("juegos"))
    best = None
    if current_user.is_authenticated:
        best = db.session.query(db.func.max(QuizAttempt.score)).filter_by(user_id=current_user.id, total=len(questions)).scalar()
    return render_template("games.html", questions=questions, best=best)

ARTICLES = [
    ("historia", "Historia del mate", "La yerba mate forma parte de la historia de distintos pueblos de Sudamérica. Su consumo y sus formas de preparación cambiaron con el tiempo, pero conservan una fuerte dimensión social."),
    ("yerba", "La planta y la yerba", "La yerba mate proviene de Ilex paraguariensis, un árbol nativo de regiones subtropicales de Sudamérica. Las hojas pasan por procesos de cosecha, sapecado, secado, estacionamiento y molienda."),
    ("preparacion", "Cómo preparar un buen mate", "Llená el recipiente hasta aproximadamente tres cuartas partes, incliná para formar una montañita, humedecé un sector con agua tibia y colocá la bombilla. Cebá de a poco sin inundar toda la yerba."),
    ("temperatura", "Temperatura del agua", "Muchas personas prefieren cebar entre 70 y 80 °C. Es una referencia orientativa: evitá el agua hirviendo y cuidá siempre el riesgo de quemaduras."),
    ("terere", "Tereré", "El tereré es una forma de preparar yerba mate con agua fría o muy fresca, a menudo con hielo y hierbas o cítricos. Es especialmente popular en Paraguay."),
    ("accesorios", "Mates y bombillas", "Hay recipientes de calabaza, madera, vidrio, cerámica, acero y otros materiales. Cada uno tiene cuidados distintos; seguí las indicaciones del fabricante.")
]
@app.route("/enciclopedia")
def enciclopedia():
    return render_template("encyclopedia.html", articles=ARTICLES)

@app.route("/enciclopedia/<slug>")
def articulo(slug):
    article = next((a for a in ARTICLES if a[0] == slug), None)
    if not article:
        abort(404)
    return render_template("article.html", article=article)

@app.route("/retos", methods=["GET", "POST"])
def retos():
    week = datetime.utcnow().strftime("%G-W%V")
    challenges = [
        {"slug": "ritual", "title": "Tu ritual matero", "description": "Compartí cuál es tu momento favorito para tomar mate y por qué.", "icon": "🧉", "points": 20},
        {"slug": "aprendizaje", "title": "Un dato nuevo", "description": "Aprendé algo de la enciclopedia y contalo con tus palabras.", "icon": "📚", "points": 20},
        {"slug": "ronda", "title": "Abrí la ronda", "description": "Iniciá una conversación amable para conocer a otros materos.", "icon": "🤝", "points": 30}
    ]
    completed = set()
    if current_user.is_authenticated:
        completed = {entry.challenge_key.split("|")[0] for entry in ChallengeEntry.query.filter_by(user_id=current_user.id).all() if entry.challenge_key.endswith("|" + week)}
    if request.method == "POST":
        if not current_user.is_authenticated:
            return redirect(url_for("login"))
        slug = request.form.get("challenge", "")
        body = request.form.get("body", "").strip()
        challenge = next((item for item in challenges if item["slug"] == slug), None)
        if not challenge or len(body) < 8 or len(body) > 1200:
            flash("Elegí un reto y escribí una participación de al menos 8 caracteres.", "error")
        elif slug in completed:
            flash("Ya participaste de este reto esta semana. ¡Nos vemos en el próximo!", "info")
        else:
            entry = ChallengeEntry(challenge_key=slug + "|" + week, user_id=current_user.id, points=challenge["points"])
            post = Post(title="Reto matero: " + challenge["title"], body=body, author=current_user)
            db.session.add_all([entry, post])
            db.session.commit()
            flash(f"¡Reto completado! Sumaste {challenge['points']} puntos materos.", "success")
            return redirect(url_for("retos"))
        return redirect(url_for("retos"))
    if current_user.is_authenticated:
        completed = {entry.challenge_key.split("|")[0] for entry in ChallengeEntry.query.filter_by(user_id=current_user.id).all() if entry.challenge_key.endswith("|" + week)}
    return render_template("challenges.html", challenges=challenges, completed=completed, week=week)


@app.route("/ranking")
def ranking():
    users = User.query.all()
    rows = []
    for user in users:
        challenge_points = db.session.query(db.func.coalesce(db.func.sum(ChallengeEntry.points), 0)).filter_by(user_id=user.id).scalar()
        quiz_best = db.session.query(db.func.coalesce(db.func.max(QuizAttempt.score), 0)).filter_by(user_id=user.id).scalar()
        quiz_total = db.session.query(db.func.coalesce(db.func.max(QuizAttempt.total), 7)).filter_by(user_id=user.id).scalar()
        points = int(challenge_points or 0)
        if points or user.posts:
            level = "Leyenda matera" if points >= 300 else "Experto cebador" if points >= 150 else "Matero frecuente" if points >= 50 else "Recién llegado"
            rows.append({"user": user, "points": points, "level": level, "best": int(quiz_best or 0), "quiz_total": int(quiz_total or 7)})
    rows.sort(key=lambda item: (item["points"], item["user"].username.lower()), reverse=True)
    return render_template("ranking.html", ranking=rows[:50])

@app.route("/notificaciones")
@login_required
def notificaciones():
    items = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(50).all()
    for item in items:
        item.is_read = True
    db.session.commit()
    return render_template("notifications.html", notifications=items)

@app.route("/reaccionar/<int:post_id>", methods=["POST"])
@login_required
def reaccionar(post_id):
    post = db.get_or_404(Post, post_id)
    if post.is_hidden and current_user.role != "admin":
        abort(404)
    reaction = PostReaction.query.filter_by(post_id=post.id, user_id=current_user.id).first()
    if reaction:
        db.session.delete(reaction)
        flash("Quitaste tu matecito de apoyo.", "info")
    else:
        db.session.add(PostReaction(post_id=post.id, user_id=current_user.id))
        if post.user_id != current_user.id:
            db.session.add(Notification(user_id=post.user_id, actor_id=current_user.id, message=f"@{current_user.username} dejó un 🧉 en tu publicación.", target_url=url_for("post_detail", post_id=post.id)))
        flash("¡Dejaste un matecito de apoyo!", "success")
    db.session.commit()
    return redirect(request.referrer if request.referrer and request.referrer.startswith("/") and not request.referrer.startswith("//") else url_for("comunidad"))

@app.route("/admin")
@admin_required
def admin():
    return render_template("admin.html",
        users=User.query.order_by(User.created_at.desc()).limit(50).all(),
        posts=Post.query.order_by(Post.created_at.desc()).limit(50).all(),
        stats={"users": User.query.count(), "posts": Post.query.count(), "comments": Comment.query.count()})

@app.route("/admin/post/<int:post_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_post(post_id):
    post = db.get_or_404(Post, post_id)
    post.is_hidden = not post.is_hidden
    db.session.commit()
    flash("Estado de la publicación actualizado.", "success")
    return redirect(url_for("admin"))

@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", code=403, message="No tenés permiso para entrar a esta sección."), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="No encontramos esa página."), 404

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
