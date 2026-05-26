from app import db
from app.models.user import User
from app.models.service import Service
from app.models.config import SystemConfig
from app.models.media import MediaItem
from app.models.vehicle_type import VehicleType
from app.models.fixed_route import FixedRoute


def seed_database():
    _seed_admin()
    _seed_servicos()
    _seed_configs()
    _seed_midia()
    _seed_veiculos()
    _seed_rotas_fixas()
    db.session.commit()
    print('[OK] Seeds executados com sucesso.')


def criar_admin(nome, email, telefone, senha):
    if User.query.filter_by(email=email).first():
        print(f'[!] Usuario {email} ja existe.')
        return
    admin = User(nome=nome, email=email, telefone=telefone, role='admin',
                 ativo=True, email_verificado=True)
    admin.set_password(senha)
    db.session.add(admin)
    db.session.commit()


def _seed_admin():
    if not User.query.filter_by(role='admin').first():
        admin = User(
            nome='Administrador',
            email='admin@taxidabalada.com.br',
            telefone='(11) 99999-9999',
            role='admin',
            ativo=True,
            email_verificado=True,
        )
        admin.set_password('Admin@123')
        db.session.add(admin)
        print('[OK] Admin padrao criado: admin@taxidabalada.com.br / Admin@123')


def _seed_servicos():
    if Service.query.count() > 0:
        return
    servicos = [
        Service(nome='Corrida Urbana', tipo='urbano',
                descricao='Transporte rápido e seguro dentro da cidade.',
                valor_base=5.50, valor_por_km=3.50, icone='bi-car-front', ordem=1, ativo=True, exibir_valor=True),
        Service(nome='Viagem Intermunicipal', tipo='viagem',
                descricao='Viagens confortáveis entre cidades e estados.',
                valor_base=50.00, valor_por_km=2.80, exige_entrada=True,
                percentual_entrada=0.30, icone='bi-map', ordem=2, ativo=True, exibir_valor=True),
        Service(nome='Passeio Turístico', tipo='turistico',
                descricao='Roteiros turísticos personalizados com guia local.',
                valor_base=150.00, valor_por_hora=80.00, exige_entrada=True,
                percentual_entrada=0.50, icone='bi-camera', duracao_horas=4.0, ordem=3, ativo=True, exibir_valor=True),
        Service(nome='Transfer Aeroporto', tipo='viagem',
                descricao='Transfer pontual para embarques e desembarques.',
                valor_base=80.00, valor_por_km=3.00, icone='bi-airplane', ordem=4, ativo=True, exibir_valor=True),
    ]
    db.session.add_all(servicos)


def _seed_configs():
    defaults = [
        ('nome_empresa', 'Taxi da Balada', 'Nome da empresa', 'texto', 'geral'),
        ('slogan', 'Sua viagem, nosso compromisso', 'Slogan da empresa', 'texto', 'geral'),
        ('telefone_contato', '+55 (11) 99999-9999', 'Telefone de contato', 'texto', 'geral'),
        ('email_contato', 'contato@taxidabalada.com.br', 'E-mail de contato', 'texto', 'geral'),
        ('cidade_base', 'São Paulo, SP', 'Cidade base', 'texto', 'geral'),
        ('valor_km_urbano', '3.50', 'Valor por km urbano', 'numero', 'financeiro'),
        ('valor_km_viagem', '2.80', 'Valor por km em viagem', 'numero', 'financeiro'),
        ('valor_bandeirada', '5.50', 'Valor da bandeirada', 'numero', 'financeiro'),
        ('valor_hora_espera', '35.00', 'Valor por hora de espera', 'numero', 'financeiro'),
        ('percentual_entrada', '0.30', 'Percentual de entrada padrão', 'numero', 'financeiro'),
        ('percentual_sazonal', '0', 'Percentual sazonal sobre rotas fixas (ex: 30 para 30%)', 'numero', 'financeiro'),
        ('whatsapp_direto', '5511999999999', 'WhatsApp direto (com código do país)', 'texto', 'contato'),
        ('instagram', '', 'URL do Instagram', 'texto', 'redes_sociais'),
        ('facebook', '', 'URL do Facebook', 'texto', 'redes_sociais'),
    ]
    for chave, valor, descricao, tipo, grupo in defaults:
        if not SystemConfig.query.filter_by(chave=chave).first():
            db.session.add(SystemConfig(chave=chave, valor=valor,
                                        descricao=descricao, tipo=tipo, grupo=grupo))


def _seed_veiculos():
    if VehicleType.query.count() > 0:
        return
    veiculos = [
        VehicleType(nome='Carro Popular', descricao='Sedan ou hatch até 4 passageiros.',
                    icone='bi-car-front', capacidade_min=1, capacidade_max=4,
                    multiplicador=1.0, ordem=1, ativo=True),
        VehicleType(nome='SUV / Executivo', descricao='SUV ou veículo executivo até 5 passageiros.',
                    icone='bi-car-front-fill', capacidade_min=1, capacidade_max=5,
                    multiplicador=1.5, ordem=2, ativo=True),
        VehicleType(nome='Van 7 Lugares', descricao='Van ou Minivan para até 7 passageiros.',
                    icone='bi-bus-front', capacidade_min=5, capacidade_max=7,
                    multiplicador=2.0, ordem=3, ativo=True),
        VehicleType(nome='Van 12 Lugares', descricao='Van grande para até 12 passageiros.',
                    icone='bi-bus-front-fill', capacidade_min=8, capacidade_max=12,
                    multiplicador=2.5, ordem=4, ativo=True),
        VehicleType(nome='Micro-ônibus 22 Lugares', descricao='Micro-ônibus para até 22 passageiros.',
                    icone='bi-bus-front', capacidade_min=13, capacidade_max=22,
                    multiplicador=3.5, ordem=5, ativo=True),
        VehicleType(nome='Ônibus 46 Lugares', descricao='Ônibus rodoviário para até 46 passageiros.',
                    icone='bi-bus-front-fill', capacidade_min=23, capacidade_max=46,
                    multiplicador=5.0, ordem=6, ativo=True),
    ]
    db.session.add_all(veiculos)


def _seed_rotas_fixas():
    if FixedRoute.query.count() > 0:
        return
    rotas = [
        # Aeroporto → Destino
        FixedRoute(origem='Aeroporto', destino='Caraíva', valor=600.00, ativo=True, ordem=1),
        FixedRoute(origem='Aeroporto', destino='Espelho', valor=500.00, ativo=True, ordem=2),
        FixedRoute(origem='Aeroporto', destino='Itapororoca - Aldeia', valor=400.00, ativo=True, ordem=3),
        FixedRoute(origem='Aeroporto', destino='Itapororoca - Sta Rita', valor=400.00, ativo=True, ordem=4),
        FixedRoute(origem='Aeroporto', destino='Itapororoca - Tutabel', valor=400.00, ativo=True, ordem=5),
        FixedRoute(origem='Aeroporto', destino='Trancoso - Centro', valor=380.00, ativo=True, ordem=6),
        FixedRoute(origem='Aeroporto', destino='Trancoso - Início Itapororoca', valor=380.00, ativo=True, ordem=7),
        # Trancoso → Destino
        FixedRoute(origem='Trancoso', destino='Alto Segredo', valor=50.00, ativo=True, ordem=8),
        FixedRoute(origem='Trancoso', destino='Arraial - Balsa', valor=300.00, ativo=True, ordem=9),
        FixedRoute(origem='Trancoso', destino='Arraial - Centro', valor=250.00, ativo=True, ordem=10),
        FixedRoute(origem='Trancoso', destino='Arraial - Pitinga', valor=250.00, ativo=True, ordem=11),
        FixedRoute(origem='Trancoso', destino='Cabrália', valor=500.00, ativo=True, ordem=12),
        FixedRoute(origem='Trancoso', destino='Caraíva', valor=380.00, ativo=True, ordem=13),
        FixedRoute(origem='Trancoso', destino='Caravelas', valor=1700.00, ativo=True, ordem=14),
        FixedRoute(origem='Trancoso', destino='Casa Suka', valor=70.00, ativo=True, ordem=15),
        FixedRoute(origem='Trancoso', destino='Club Med', valor=150.00, ativo=True, ordem=16),
        FixedRoute(origem='Trancoso', destino='Cond. Calé', valor=80.00, ativo=True, ordem=17),
        FixedRoute(origem='Trancoso', destino='Coqueiro Alto', valor=150.00, ativo=True, ordem=18),
        FixedRoute(origem='Trancoso', destino='Coroa Vermelha', valor=400.00, ativo=True, ordem=19),
        FixedRoute(origem='Trancoso', destino='Cumuruxatiba', valor=1400.00, ativo=True, ordem=20),
        FixedRoute(origem='Trancoso', destino='Curumbau', valor=1400.00, ativo=True, ordem=21),
        FixedRoute(origem='Trancoso', destino='Espelho', valor=300.00, ativo=True, ordem=22),
        FixedRoute(origem='Trancoso', destino="Estrela D'Água", valor=50.00, ativo=True, ordem=23),
        FixedRoute(origem='Trancoso', destino='Eunápolis', valor=380.00, ativo=True, ordem=24),
        FixedRoute(origem='Trancoso', destino='Fazano', valor=100.00, ativo=True, ordem=25),
        FixedRoute(origem='Trancoso', destino='Fazenda Rio da Barra', valor=90.00, ativo=True, ordem=26),
        FixedRoute(origem='Trancoso', destino='Fazenda Sta Rita', valor=150.00, ativo=True, ordem=27),
        FixedRoute(origem='Trancoso', destino='Ilhéus', valor=1700.00, ativo=True, ordem=28),
        FixedRoute(origem='Trancoso', destino='Itabela', valor=400.00, ativo=True, ordem=29),
        FixedRoute(origem='Trancoso', destino='Itacaré', valor=2000.00, ativo=True, ordem=30),
        FixedRoute(origem='Trancoso', destino='Itaporanga', valor=180.00, ativo=True, ordem=31),
        FixedRoute(origem='Trancoso', destino='Itapororoca - Altos', valor=100.00, ativo=True, ordem=32),
        FixedRoute(origem='Trancoso', destino='Itapororoca - Início', valor=70.00, ativo=True, ordem=33),
        FixedRoute(origem='Trancoso', destino='Itapororoca - Tutabar', valor=130.00, ativo=True, ordem=34),
        FixedRoute(origem='Trancoso', destino='Itaquena', valor=150.00, ativo=True, ordem=35),
        FixedRoute(origem='Trancoso', destino='Jacumã', valor=300.00, ativo=True, ordem=36),
        FixedRoute(origem='Trancoso', destino="Mª Viuva", valor=50.00, ativo=True, ordem=37),
        FixedRoute(origem='Trancoso', destino='P. Cajueiro', valor=50.00, ativo=True, ordem=38),
        FixedRoute(origem='Trancoso', destino='Mirante R. Verde', valor=50.00, ativo=True, ordem=39),
        FixedRoute(origem='Trancoso', destino='Morro Cientista', valor=60.00, ativo=True, ordem=40),
        FixedRoute(origem='Trancoso', destino='P. AWÊ', valor=50.00, ativo=True, ordem=41),
        FixedRoute(origem='Trancoso', destino='P. Bahia Bonita', valor=50.00, ativo=True, ordem=42),
        FixedRoute(origem='Trancoso', destino='P. Recanto Trancoso', valor=50.00, ativo=True, ordem=43),
        FixedRoute(origem='Trancoso', destino='P. Suítes Nativas', valor=50.00, ativo=True, ordem=44),
        FixedRoute(origem='Trancoso', destino='P. Travel In', valor=50.00, ativo=True, ordem=45),
        FixedRoute(origem='Trancoso', destino='Patimirim', valor=150.00, ativo=True, ordem=46),
        FixedRoute(origem='Trancoso', destino='Pedro Grande', valor=80.00, ativo=True, ordem=47),
        FixedRoute(origem='Trancoso', destino='Prado', valor=1300.00, ativo=True, ordem=48),
        FixedRoute(origem='Trancoso', destino='Praia Coqueiro', valor=50.00, ativo=True, ordem=49),
        FixedRoute(origem='Trancoso', destino='Praia Nativos', valor=50.00, ativo=True, ordem=50),
        FixedRoute(origem='Trancoso', destino='Praia Rio Verde', valor=50.00, ativo=True, ordem=51),
        FixedRoute(origem='Trancoso', destino='Praia Tartarugas', valor=90.00, ativo=True, ordem=52),
        FixedRoute(origem='Trancoso', destino='Praia Rio da Barra', valor=90.00, ativo=True, ordem=53),
        FixedRoute(origem='Trancoso', destino='Rest. Floresta', valor=150.00, ativo=True, ordem=54),
        FixedRoute(origem='Trancoso', destino='Rua dos Macacos', valor=70.00, ativo=True, ordem=55),
        FixedRoute(origem='Trancoso', destino='Rua Piri', valor=50.00, ativo=True, ordem=56),
        FixedRoute(origem='Trancoso', destino='Salvador', valor=3300.00, ativo=True, ordem=57),
        FixedRoute(origem='Trancoso', destino='Santo André', valor=650.00, ativo=True, ordem=58),
        FixedRoute(origem='Trancoso', destino='Sapirara', valor=100.00, ativo=True, ordem=59),
        FixedRoute(origem='Trancoso', destino='Serraria', valor=150.00, ativo=True, ordem=60),
        FixedRoute(origem='Trancoso', destino='Shandó', valor=50.00, ativo=True, ordem=61),
        FixedRoute(origem='Trancoso', destino='Tacipuera', valor=150.00, ativo=True, ordem=62),
        FixedRoute(origem='Trancoso', destino='Taipe', valor=180.00, ativo=True, ordem=63),
        FixedRoute(origem='Trancoso', destino='Tangará', valor=50.00, ativo=True, ordem=64),
        FixedRoute(origem='Trancoso', destino="Teatro L'Occitane", valor=150.00, ativo=True, ordem=65),
        FixedRoute(origem='Trancoso', destino='Teixeira de Freitas', valor=1200.00, ativo=True, ordem=66),
        FixedRoute(origem='Trancoso', destino='Terra Vista Aerop', valor=150.00, ativo=True, ordem=67),
        FixedRoute(origem='Trancoso', destino='Terra Vista Golf', valor=150.00, ativo=True, ordem=68),
        FixedRoute(origem='Trancoso', destino='Terra Vista Vilas', valor=100.00, ativo=True, ordem=69),
        FixedRoute(origem='Trancoso', destino='Trancosinho', valor=50.00, ativo=True, ordem=70),
        FixedRoute(origem='Trancoso', destino='Trevo', valor=80.00, ativo=True, ordem=71),
        FixedRoute(origem='Trancoso', destino='Tutabel', valor=130.00, ativo=True, ordem=72),
        FixedRoute(origem='Trancoso', destino='Vale Verde', valor=250.00, ativo=True, ordem=73),
        FixedRoute(origem='Trancoso', destino='Villa Guigó', valor=50.00, ativo=True, ordem=74),
        FixedRoute(origem='Trancoso', destino='Villas', valor=50.00, ativo=True, ordem=75),
    ]
    db.session.add_all(rotas)
    print(f'[OK] {len(rotas)} rotas fixas criadas.')


def _seed_midia():
    if MediaItem.query.count() > 0:
        return
    items = [
        MediaItem(titulo='Bem-vindo ao Taxi da Balada', tipo='imagem',
                  url_externa='https://images.unsplash.com/photo-1449965408869-eaa3f722e40d?w=1400',
                  alt_text='Taxista profissional', secao='carousel', ordem=1, ativo=True,
                  descricao='Transporte seguro e confiável para você e sua família.'),
        MediaItem(titulo='Viagens com Conforto', tipo='imagem',
                  url_externa='https://images.unsplash.com/photo-1544620347-c4fd4a3d5957?w=1400',
                  alt_text='Viagem confortável', secao='carousel', ordem=2, ativo=True,
                  descricao='Viagens intermunicipais com todo conforto e segurança.'),
        MediaItem(titulo='Passeios Turísticos', tipo='imagem',
                  url_externa='https://images.unsplash.com/photo-1502920917128-1aa500764cbd?w=1400',
                  alt_text='Turismo local', secao='carousel', ordem=3, ativo=True,
                  descricao='Descubra os melhores pontos turísticos da região.'),
    ]
    db.session.add_all(items)
