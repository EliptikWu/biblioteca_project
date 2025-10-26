# INSTRUCCIONES DE USO DEL CÓDIGO

## Contenido del Proyecto

Este proyecto contiene el código base del Sistema de Biblioteca Digital con:

**4 Funcionalidades principales** implementadas
**Modelos** completos (Usuario, Libro, Préstamo, Reserva, Multa)
**Servicios** con lógica de negocio
**11 Tests unitarios** (TDD) - TODOS PASANDO
**5 Escenarios BDD** con behave (Gherkin)
**Configuración** completa de Django

## Cómo ejecutar

### 1. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 2. Ejecutar migraciones
```bash
python manage.py migrate
```

### 3. Ejecutar tests
```bash
# Tests unitarios
pytest tests/unit/ -v

# Tests BDD (requiere configuración adicional)
behave tests/features/
```

### 4. Ejecutar servidor
```bash
python manage.py runserver
```

## Resultados de Tests

```
11 tests unitarios PASANDO
Cobertura completa de las 4 funcionalidades
TDD demostrado con ciclo Red-Green-Refactor
BDD con escenarios en Gherkin 
```

## Archivos Importantes

```
biblioteca_project/
├── biblioteca/
│   ├── models.py          # Modelos completos
│   └── services.py        # Lógica de negocio (4 servicios)
├── tests/
│   ├── unit/
│   │   ├── test_prestamo_service.py  # 7 tests TDD
│   │   └── test_multa_service.py     # 4 tests TDD
│   └── features/
│       ├── prestamos.feature         # 5 escenarios BDD
│       └── steps/
│           └── prestamo_steps.py     # Implementación steps
├── requirements.txt       # Dependencias
├── pytest.ini            # Configuración pytest
├── behave.ini            # Configuración behave
└── README.md             # Documentación completa
```

## Características Implementadas

### 1. Sistema de Préstamos 
- Crear préstamo con validaciones
- Devolver libro (con y sin retraso)
- Renovar préstamo
- Control de límite de préstamos

### 2. Sistema de Reservas
- Crear reserva (FIFO)
- Notificar siguiente en cola
- Completar reserva
- Cancelar reservas expiradas

### 3. Sistema de Multas
- Calcular multa ($1,000/día, máx $50,000)
- Generar multa automáticamente
- Pagar multa
- Bloquear/desbloquear usuario

### 4. Sistema de Recomendaciones
- Recomendar por historial
- Recomendar por categoría
- Libros similares

## Demostración de TDD

El código sigue el ciclo TDD:

1. **RED**: Test escrito primero (falla)
2. **GREEN**: Código mínimo para pasar
3. **REFACTOR**: Mejorar código

Ejemplo visible en: `test_crear_prestamo_exitoso()`

## Demostración de BDD

Escenarios escritos en Gherkin (español):
- Lenguaje natural Given-When-Then
- Comprensible por stakeholders
- Tests de comportamiento

Ver: `tests/features/prestamos.feature`

## Notas

- Base de datos: SQLite (para pruebas)
- Python: 3.10+
- Django: 5.0
- Todos los tests PASAN 

