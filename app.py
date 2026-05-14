import os
import logging
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from collections import defaultdict
from sqlalchemy.exc import SQLAlchemyError

# Configure basic logging for production
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Production-safe configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_secret_key_change_in_production')

# Ensure instance folder exists for SQLite in production environments
base_dir = os.path.abspath(os.path.dirname(__file__))
instance_dir = os.path.join(base_dir, 'instance')
os.makedirs(instance_dir, exist_ok=True)

db_path = os.path.join(instance_dir, 'recipes.db')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{db_path}')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class Recipe(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    base_litres = db.Column(db.Float, nullable=False)
    ingredients = db.relationship('Ingredient', backref='recipe', lazy=True, cascade='all, delete-orphan')

class Ingredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False, default='Other')
    name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipe.id'), nullable=False)

# Initialize database safely
with app.app_context():
    try:
        db.create_all()
    except Exception as e:
        logger.error(f"Error initializing database: {e}")

# ==========================================
# Routes
# ==========================================

@app.route('/')
def index():
    try:
        recipes = Recipe.query.all()
        return render_template('index.html', recipes=recipes)
    except Exception as e:
        logger.error(f"Error fetching recipes: {e}")
        flash("An error occurred while loading recipes.", "error")
        return render_template('index.html', recipes=[])

@app.route('/add', methods=['GET', 'POST'])
def add_recipe():
    if request.method == 'POST':
        name = request.form.get('name')
        base_litres = request.form.get('base_litres')
        
        # 1. Validate main recipe inputs
        if not name or not base_litres:
            flash('Recipe name and base quantity are required!', 'error')
            return redirect(url_for('add_recipe'))
        
        try:
            base_litres = float(base_litres)
            if base_litres <= 0:
                flash('Base quantity must be greater than zero.', 'error')
                return redirect(url_for('add_recipe'))
        except ValueError:
            flash('Base quantity must be a valid number.', 'error')
            return redirect(url_for('add_recipe'))

        try:
            new_recipe = Recipe(name=name.strip(), base_litres=base_litres)
            db.session.add(new_recipe)
            db.session.flush() # To get the new_recipe.id before committing

            ingredient_categories = request.form.getlist('ingredient_category[]')
            ingredient_names = request.form.getlist('ingredient_name[]')
            ingredient_quantities = request.form.getlist('ingredient_quantity[]')
            ingredient_units = request.form.getlist('ingredient_unit[]')

            # 2. Add valid ingredients preventing empty entries
            ingredients_added = False
            for i in range(len(ingredient_names)):
                ing_name = ingredient_names[i].strip()
                ing_qty = ingredient_quantities[i].strip()
                ing_unit = ingredient_units[i].strip()
                
                if ing_name and ing_qty and ing_unit:
                    try:
                        qty = float(ing_qty)
                        if qty <= 0:
                            continue # Ignore zero or negative quantities
                            
                        cat = ingredient_categories[i].strip() if i < len(ingredient_categories) else 'Other'
                        ingredient = Ingredient(
                            category=cat,
                            name=ing_name,
                            quantity=qty,
                            unit=ing_unit,
                            recipe_id=new_recipe.id
                        )
                        db.session.add(ingredient)
                        ingredients_added = True
                    except ValueError:
                        continue # Skip invalid numbers

            if not ingredients_added:
                db.session.rollback()
                flash('You must add at least one valid ingredient.', 'error')
                return redirect(url_for('add_recipe'))

            db.session.commit()
            flash('Recipe added successfully!', 'success')
            return redirect(url_for('index'))
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"Database error while adding recipe: {e}")
            flash('A database error occurred. Please try again.', 'error')
            return redirect(url_for('add_recipe'))
            
    return render_template('add_recipe.html')

@app.route('/edit/<int:recipe_id>', methods=['GET', 'POST'])
def edit_recipe(recipe_id):
    recipe = Recipe.query.get_or_404(recipe_id)
    
    if request.method == 'POST':
        name = request.form.get('name')
        base_litres = request.form.get('base_litres')
        
        # 1. Validate inputs
        if not name or not base_litres:
            flash('Recipe name and base quantity are required!', 'error')
            return redirect(url_for('edit_recipe', recipe_id=recipe.id))
            
        try:
            parsed_litres = float(base_litres)
            if parsed_litres <= 0:
                flash('Base quantity must be greater than zero.', 'error')
                return redirect(url_for('edit_recipe', recipe_id=recipe.id))
            recipe.base_litres = parsed_litres
            recipe.name = name.strip()
        except ValueError:
            flash('Base quantity must be a valid number.', 'error')
            return redirect(url_for('edit_recipe', recipe_id=recipe.id))
            
        try:
            # Clear old ingredients safely
            Ingredient.query.filter_by(recipe_id=recipe.id).delete()
            
            ingredient_categories = request.form.getlist('ingredient_category[]')
            ingredient_names = request.form.getlist('ingredient_name[]')
            ingredient_quantities = request.form.getlist('ingredient_quantity[]')
            ingredient_units = request.form.getlist('ingredient_unit[]')

            # 2. Add updated ingredients ensuring none are empty
            ingredients_added = False
            for i in range(len(ingredient_names)):
                ing_name = ingredient_names[i].strip()
                ing_qty = ingredient_quantities[i].strip()
                ing_unit = ingredient_units[i].strip()
                
                if ing_name and ing_qty and ing_unit:
                    try:
                        qty = float(ing_qty)
                        if qty <= 0:
                            continue
                            
                        cat = ingredient_categories[i].strip() if i < len(ingredient_categories) else 'Other'
                        ingredient = Ingredient(
                            category=cat,
                            name=ing_name,
                            quantity=qty,
                            unit=ing_unit,
                            recipe_id=recipe.id
                        )
                        db.session.add(ingredient)
                        ingredients_added = True
                    except ValueError:
                        continue

            if not ingredients_added:
                db.session.rollback()
                flash('You must have at least one valid ingredient.', 'error')
                return redirect(url_for('edit_recipe', recipe_id=recipe.id))

            db.session.commit()
            flash('Recipe updated successfully!', 'success')
            return redirect(url_for('index'))
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"Database error while editing recipe: {e}")
            flash('A database error occurred. Please try again.', 'error')
            return redirect(url_for('edit_recipe', recipe_id=recipe.id))
            
    return render_template('edit_recipe.html', recipe=recipe)

@app.route('/delete/<int:recipe_id>', methods=['POST'])
def delete_recipe(recipe_id):
    try:
        recipe = Recipe.query.get_or_404(recipe_id)
        db.session.delete(recipe)
        db.session.commit()
        flash('Recipe deleted successfully!', 'success')
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error while deleting recipe: {e}")
        flash('Could not delete recipe due to a database error.', 'error')
        
    return redirect(url_for('index'))

@app.route('/calculate', methods=['GET', 'POST'])
def calculate():
    try:
        recipes = Recipe.query.all()
    except Exception as e:
        logger.error(f"Error fetching recipes for calculation: {e}")
        recipes = []
        
    if request.method == 'POST':
        recipe_ids = request.form.getlist('recipe_id[]')
        required_litres_list = request.form.getlist('required_litres[]')
        
        if not recipe_ids or not required_litres_list:
            flash('Please select at least one recipe and enter required litres.', 'error')
            return redirect(url_for('calculate'))
            
        recipe_sheets = []
        
        # combined_ingredients structure: dict[category] -> dict[(name, unit)] -> float (total quantity)
        combined_ingredients = defaultdict(lambda: defaultdict(float))
        valid_selections = 0
        
        for i in range(len(recipe_ids)):
            r_id_str = recipe_ids[i]
            r_litres_str = required_litres_list[i] if i < len(required_litres_list) else ""
            
            if not r_id_str or not r_litres_str.strip():
                continue
                
            try:
                r_id = int(r_id_str)
                req_litres = float(r_litres_str)
                if req_litres <= 0:
                    continue # Skip zero or negative litres
            except ValueError:
                continue # Skip invalid inputs safely
                
            try:
                recipe = Recipe.query.get(r_id)
            except SQLAlchemyError as e:
                logger.error(f"Database query failed for recipe ID {r_id}: {e}")
                continue # Safely skip if db errors out on this query
                
            # Prevent Division by Zero & validate recipe existence
            if recipe and recipe.base_litres > 0: 
                valid_selections += 1
                ratio = req_litres / recipe.base_litres
                
                recipe_categories = defaultdict(list)
                
                # Process ingredients scaling
                for ingredient in recipe.ingredients:
                    final_quantity = ingredient.quantity * ratio
                    cat = ingredient.category
                    name = ingredient.name.strip().title() # Title case to ensure grouping matching
                    unit = ingredient.unit.strip().lower() # Lowercase to ensure grouping matching
                    
                    # Store in individual recipe sheet
                    recipe_categories[cat].append({
                        'name': name,
                        'quantity': round(final_quantity, 2),
                        'unit': unit
                    })
                    
                    # Accumulate in combined master sheet
                    combined_ingredients[cat][(name, unit)] += final_quantity
                    
                # Sort ingredients alphabetically inside each category for this recipe
                for cat in recipe_categories:
                    recipe_categories[cat] = sorted(recipe_categories[cat], key=lambda x: x['name'])
                    
                recipe_sheets.append({
                    'id': f'recipe_{i}_{recipe.id}', # Generate unique tab ID to prevent collisions
                    'name': recipe.name,
                    'base_litres': recipe.base_litres,
                    'target_litres': req_litres,
                    'categories': dict(recipe_categories)
                })
                
        if valid_selections == 0:
            flash('No valid recipes selected, or zero litres entered.', 'error')
            return redirect(url_for('calculate'))
            
        # Format the combined sheet dictionary for Jinja2 template rendering
        combined_sheet = {}
        for cat, items in combined_ingredients.items():
            combined_sheet[cat] = []
            for (name, unit), qty in items.items():
                combined_sheet[cat].append({
                    'name': name,
                    'quantity': round(qty, 2),
                    'unit': unit
                })
            # Sort categories alphabetically by ingredient name
            combined_sheet[cat] = sorted(combined_sheet[cat], key=lambda x: x['name'])
            
        return render_template('result.html', 
                               recipe_sheets=recipe_sheets, 
                               combined_sheet=combined_sheet)

    return render_template('calculate.html', recipes=recipes)

if __name__ == '__main__':
    # Determine debug mode from environment variable (Defaults to False for Production)
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    # Use PORT from environment or fallback to 5000 (Required for Render/Railway)
    port = int(os.environ.get('PORT', 5000))
    # host='0.0.0.0' exposes server on all IPs, necessary for containerized deployment
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
