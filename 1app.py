from flask import Flask, request, render_template

app = Flask(__name__)

@app.route("/add")
def add_page():
    return render_template("add_numbers.html")

@app.route("/sum", methods=["POST"])
def show_sum():
    n1 = int(request.form.get("num1"))
    n2 = int(request.form.get("num2"))
    return f"<h1>Sum is: {n1 + n2}</h1>"

if __name__ == "__main__":
    app.run(debug=True)
