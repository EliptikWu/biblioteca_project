# Sistema de Biblioteca Digital

Sistema de gestión de biblioteca digital desarrollado con Django, implementando metodologías TDD (Test-Driven Development) y BDD (Behavior-Driven Development).

## Características

### 4 Funcionalidades Clave

1. **Sistema de Préstamos Inteligente**
   - Gestión automática de fechas de vencimiento
   - Renovaciones automáticas
   - Cálculo de multas por retraso
   - Límite de libros simultáneos por usuario

2. **Sistema de Reservas con Cola de Espera**
   - Reservar libros no disponibles
   - Cola ordenada (FIFO)
   - Notificaciones automáticas
   - Cancelación automática de reservas expiradas

3. **Sistema de Multas Automatizado**
   - Cálculo automático ($1,000 COP/día, máx $50,000)
   - Gestión de pagos
   - Bloqueo/desbloqueo automático de usuarios

4. **Sistema de Recomendaciones**
   - Recomendaciones basadas en historial
   - Libros similares por categoría/autor
   - Libros más populares

## Tecnologías

- **Framework**: Django 5.0
- **Base de datos**: PostgreSQL 14+
- **Testing**: pytest, behave, coverage
- **Python**: 3.10+

## Instalación

### 1. Clonar repositorio
```bash
git clone <url-repositorio>
cd biblioteca_project
```

### 2. Crear entorno virtual
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar base de datos
```bash
# Crear base de datos PostgreSQL
createdb biblioteca_db

# Ejecutar migraciones
python manage.py migrate
```

### 5. Crear superusuario
```bash
python manage.py createsuperuser
```

### 6. Ejecutar servidor
```bash
python manage.py runserver
```

Acceder a: http://localhost:8000

## Ejecutar Pruebas

### Pruebas Unitarias (TDD)
```bash
# Todas las pruebas
pytest

# Solo pruebas unitarias
pytest tests/unit/

# Con reporte de cobertura
pytest --cov=biblioteca --cov-report=html

# Ver reporte HTML
open htmlcov/index.html
```

### Pruebas BDD (Behave)
```bash
# Todas las features
behave tests/features/

# Feature específico
behave tests/features/prestamos.feature

# Escenario específico por nombre
behave tests/features/ --name "Préstamo exitoso"
```

### Cobertura de Código
```bash
# Generar reporte
coverage run -m pytest
coverage report
coverage html
```

## Estructura del Proyecto

```
biblioteca_project/
├── biblioteca/              # Aplicación principal
│   ├── models.py           # Modelos (Usuario, Libro, Prestamo, etc.)
│   ├── services.py         # Lógica de negocio
│   ├── views.py            # Vistas
│   └── admin.py            # Panel de administración
├── tests/                   # Suite de pruebas
│   ├── unit/               # Tests unitarios (TDD)
│   │   ├── test_prestamo_service.py
│   │   └── test_multa_service.py
│   ├── integration/        # Tests de integración
│   └── features/           # Tests BDD (Behave)
│       ├── prestamos.feature
│       └── steps/
│           └── prestamo_steps.py
├── config/                  # Configuración Django
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── requirements.txt         # Dependencias
├── pytest.ini              # Configuración pytest
├── behave.ini              # Configuración behave
├── manage.py               # CLI Django
└── README.md               # Este archivo
```

## Métricas de Calidad

- **Cobertura de código**: ≥ 85%
- **Tests unitarios**: ~200 pruebas
- **Tests BDD**: ~30 escenarios
- **Tests de integración**: ~50 pruebas

## Roles de Usuario

1. **Lector**: Usuario regular que puede prestar libros
2. **Bibliotecario**: Gestiona préstamos y devoluciones
3. **Administrador**: Acceso completo al sistema

## Comandos Útiles

```bash
# Desarrollo
python manage.py runserver              # Servidor desarrollo
python manage.py makemigrations         # Crear migraciones
python manage.py migrate                # Aplicar migraciones
python manage.py shell                  # Shell interactivo

# Base de datos
python manage.py dbshell                # Consola PostgreSQL
python manage.py loaddata fixtures.json # Cargar datos

# Pruebas
pytest -v                               # Verbose
pytest -k "prestamo"                    # Solo tests con "prestamo"
pytest --maxfail=1                      # Detener en primer fallo
behave --tags=@critical                 # Solo escenarios críticos

# Calidad
flake8 biblioteca/                      # Linter
black biblioteca/                       # Formatter
```

## Metodologías Implementadas

### TDD (Test-Driven Development)

Ciclo **Red-Green-Refactor**:
1. **RED**: Escribir test que falla
2. **GREEN**: Código mínimo para pasar
3. **REFACTOR**: Mejorar código

### BDD (Behavior-Driven Development)

Lenguaje **Given-When-Then**:
- **Given**: Contexto inicial
- **When**: Acción ejecutada
- **Then**: Resultado esperado

## Licencia

Este proyecto fue desarrollado con fines educativos.

## Autor

**Li Kun Wu Li**  
Corporación Universitaria Empresarial Alexander von Humboldt  
Facultad de Ingenierías y Ciencias Básicas  
Armenia, Quindío - 2025
