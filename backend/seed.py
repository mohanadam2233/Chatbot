import os
from app import app
from rag import process_and_index_file

# Point to your directory
MATERIALS_DIR = os.path.join(os.path.dirname(__file__), "..", "materials")

def run_batch_ingestion():
    print("🚀 Starting Batch Ingestion...")
    with app.app_context():
        for semester in os.listdir(MATERIALS_DIR):
            sem_path = os.path.join(MATERIALS_DIR, semester)
            if not os.path.isdir(sem_path): continue
            
            for subject in os.listdir(sem_path):
                subj_path = os.path.join(sem_path, subject)
                if not os.path.isdir(subj_path): continue
                
                for filename in os.listdir(subj_path):
                    file_path = os.path.join(subj_path, filename)
                    with open(file_path, "rb") as f:
                        file_bytes = f.read()
                    
                    print(f"Ingesting: {semester}/{subject}/{filename}")
                    process_and_index_file(file_bytes, filename, semester, subject)
    print("🎉 Ingestion Complete!")

if __name__ == "__main__":
    run_batch_ingestion()