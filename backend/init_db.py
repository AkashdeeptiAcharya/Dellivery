from database import engine, Base
import models

print("Creating Dellivery database tables...")

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")