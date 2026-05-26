#!/usr/bin/env python3
"""
Script para inicializar o banco de dados do SysAgenda
"""

from app import create_app, db

def init_database():
    """Cria todas as tabelas do banco de dados"""
    app = create_app()
    
    with app.app_context():
        db.create_all()
        print("✓ Tabelas criadas com sucesso!")
        print("✓ Banco de dados inicializado!")

if __name__ == "__main__":
    init_database()
