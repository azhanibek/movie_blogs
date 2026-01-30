from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, FloatField
from wtforms.validators import DataRequired
import requests
import os
from dotenv import load_dotenv
'''
Red underlines? Install the required packages first: 
Open the Terminal in PyCharm (bottom left). 

On Windows type:
python -m pip install -r requirements.txt

On MacOS type:
pip3 install -r requirements.txt

This will install the packages from requirements.txt for this project.
'''

load_dotenv(r"..\.env")
tmdb_token = os.getenv("tmdb_api_token")

app = Flask(__name__)
app.config['SECRET_KEY'] = '8BYkEfBA6O6donzWlSihBXox7C0sKR6b'
Bootstrap5(app)

# CREATE DB
class Base(DeclarativeBase):
  pass

db = SQLAlchemy(model_class=Base)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///movies.db"
# initialize the app with the extension
db.init_app(app)


# CREATE TABLE
class Movies(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(unique=True)
    year: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(String(250))
    rating: Mapped[float] = mapped_column(Float)
    ranking: Mapped[int] = mapped_column(Integer)
    review: Mapped[str] = mapped_column(String(250))
    img_url: Mapped[str] = mapped_column(String)




class MyForm(FlaskForm):
    new_rating = FloatField('Your Rating out of 10, e.g 7.5', validators=[DataRequired()])
    new_review = StringField('Your Review', validators=[DataRequired()])
    submit_button = SubmitField()
class AddForm(FlaskForm):
    movie_title = StringField("What movie you would like to add?", validators=[DataRequired()])
    submit_button = SubmitField("Add Movie")
@app.route("/")
def home():
    movies_by_ranking = db.session.execute(db.select(Movies).order_by(Movies.rating)).scalars().all()
    for i in range(len(movies_by_ranking)):
        movies_by_ranking[i].ranking = len(movies_by_ranking) - i
    db.session.commit()
    return render_template("index.html", movies=movies_by_ranking)

@app.route('/update', methods = ["GET","POST"])
def update():
    form = MyForm()
    if request.method == "POST":
        movie_to_edit = db.get_or_404(Movies, request.args.get("id"))
        movie_to_edit.rating = form.new_rating.data
        movie_to_edit.review = form.new_review.data
        db.session.commit()
        return redirect("/")
    else:
        movie_to_edit = db.get_or_404(Movies, request.args.get("id"))
        return render_template("edit.html", movie=movie_to_edit, form = form)

@app.route("/delete/<int:id>", methods = ['GET', 'POST'])
def delete_movie(id):
    movie_to_delete = db.get_or_404(Movies, id)
    db.session.delete(movie_to_delete)
    db.session.commit()
    return redirect('/')

@app.route("/add", methods=['GET', 'POST'])
def add_movie():
    form = AddForm()
    if request.method == 'GET':
        return render_template("add.html", form= form)
    else:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {tmdb_token}"
        }
        parameters = {
            "query": form.movie_title.data
        }
        response = requests.get("https://api.themoviedb.org/3/search/movie", headers=headers, params=parameters)
        response.raise_for_status()
        return render_template("select.html", search_result = response.json()['results'])

@app.route('/movie_added')
def movie_added():
    new_movie = Movies(
        title=request.args.get("title"),
        year=request.args.get("year"),
        description=request.args.get("desc"),
        rating=0,
        ranking=99,
        review="No review",
        img_url=f"https://image.tmdb.org/t/p/w500{request.args.get("poster_path")}"
    )
    db.session.add(new_movie)
    db.session.commit()
    movie_to_edit = db.one_or_404(db.select(Movies).filter_by(title=request.args.get("title")))
    return redirect(url_for('update', id=movie_to_edit.id))

if __name__ == '__main__':
    app.run(debug=True)
