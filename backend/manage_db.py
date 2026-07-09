import sys
from app import app
from models import db, Material
from extensions import collection

def delete_all():
    print("⚠️ WARNING: This will delete ALL materials and indices. Type 'CONFIRM' to proceed.")
    if input() != "CONFIRM":
        return print("Aborted.")
    
    with app.app_context():
        Material.query.delete()
        db.session.commit()
        all_data = collection.get()
        if all_data and all_data['ids']:
            collection.delete(ids=all_data['ids'])
        print("✅ All materials cleared.")

def delete_one(filename):
    with app.app_context():
        material = Material.query.filter_by(file_name=filename).first()
        if not material:
            return print(f"❌ '{filename}' not found.")
        
        # ChromaDB removal
        results = collection.get(where={"source": material.file_name})
        if results.get("ids"):
            collection.delete(ids=results["ids"])
        
        # Postgres removal
        db.session.delete(material)
        db.session.commit()
        print(f"✅ Deleted '{filename}' successfully.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python manage_data.py --all          (Delete everything)")
        print("  python manage_data.py --file 'name'  (Delete specific file)")
    elif sys.argv[1] == "--all":
        delete_all()
    elif sys.argv[1] == "--file" and len(sys.argv) > 2:
        delete_one(sys.argv[2])