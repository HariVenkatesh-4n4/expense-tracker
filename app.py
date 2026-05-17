from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- MODELS ---------------- #

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    limit = db.Column(db.Float, nullable=False)

# ---------------- ROUTES ---------------- #

@app.route('/')
def index():
    expenses = Expense.query.order_by(Expense.date.desc()).all()

    total_expense = sum(exp.amount for exp in expenses)

    budget = Budget.query.first()
    budget_limit = budget.limit if budget else 0

    remaining = budget_limit - total_expense

    generate_chart()

    return render_template(
        'index.html',
        expenses=expenses,
        total=total_expense,
        budget=budget_limit,
        remaining=remaining
    )

# ADD EXPENSE
@app.route('/add', methods=['GET', 'POST'])
def add_expense():
    if request.method == 'POST':
        title = request.form['title']
        amount = float(request.form['amount'])
        category = request.form['category']

        expense = Expense(
            title=title,
            amount=amount,
            category=category
        )

        db.session.add(expense)
        db.session.commit()

        return redirect(url_for('index'))

    return render_template('add_expense.html')

# EDIT EXPENSE
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_expense(id):
    expense = Expense.query.get_or_404(id)

    if request.method == 'POST':
        expense.title = request.form['title']
        expense.amount = float(request.form['amount'])
        expense.category = request.form['category']

        db.session.commit()

        return redirect(url_for('index'))

    return render_template('edit_expense.html', expense=expense)

# DELETE EXPENSE
@app.route('/delete/<int:id>')
def delete_expense(id):
    expense = Expense.query.get_or_404(id)

    db.session.delete(expense)
    db.session.commit()

    return redirect(url_for('index'))

# MONTHLY REPORT
@app.route('/report')
def report():
    expenses = Expense.query.all()

    monthly_total = {}

    for exp in expenses:
        month = exp.date.strftime('%Y-%m')

        if month not in monthly_total:
            monthly_total[month] = 0

        monthly_total[month] += exp.amount

    return render_template(
        'report.html',
        monthly_total=monthly_total
    )

# BUDGET
@app.route('/budget', methods=['GET', 'POST'])
def budget():
    budget = Budget.query.first()

    if request.method == 'POST':
        limit = float(request.form['limit'])

        if budget:
            budget.limit = limit
        else:
            budget = Budget(limit=limit)
            db.session.add(budget)

        db.session.commit()

        return redirect(url_for('index'))

    return render_template('budget.html', budget=budget)

# ---------------- CHART FUNCTION ---------------- #

def generate_chart():
    expenses = Expense.query.all()

    category_data = {}

    for exp in expenses:
        if exp.category not in category_data:
            category_data[exp.category] = 0

        category_data[exp.category] += exp.amount

    if not category_data:
        return

    categories = list(category_data.keys())
    amounts = list(category_data.values())

    plt.figure(figsize=(6, 6))
    plt.pie(amounts, labels=categories, autopct='%1.1f%%')

    os.makedirs('static/charts', exist_ok=True)

    plt.savefig('static/charts/category_chart.png')
    plt.close()

# ---------------- MAIN ---------------- #

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)