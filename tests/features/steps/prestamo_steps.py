"""
Steps de BDD para gestión de préstamos
"""
from behave import given, when, then
from django.utils import timezone
from datetime import timedelta
from biblioteca.models import Usuario, Libro, Prestamo
from biblioteca.services import PrestamoService


@given('que existe un usuario "{nombre}" con email "{email}"')
def step_crear_usuario(context, nombre, email):
    """Crea un usuario de prueba"""
    username = nombre.lower().replace(' ', '_')
    context.usuario = Usuario.objects.create_user(
        username=username,
        email=email,
        first_name=nombre.split()[0],
        last_name=nombre.split()[1] if len(nombre.split()) > 1 else '',
        activo=True,
        limite_prestamos=5
    )


@given('existe un libro "{titulo}" con ISBN "{isbn}"')
def step_crear_libro(context, titulo, isbn):
    """Crea un libro de prueba"""
    context.libro = Libro.objects.create(
        titulo=titulo,
        autor='Autor de prueba',
        isbn=isbn,
        categoria='Ficción',
        editorial='Editorial de prueba',
        año_publicacion=2020,
        copias_totales=3,
        copias_disponibles=3
    )


@given('el libro "{titulo}" tiene {cantidad:d} copias disponibles')
def step_establecer_copias(context, titulo, cantidad):
    """Establece el número de copias disponibles de un libro"""
    libro = Libro.objects.get(titulo=titulo)
    libro.copias_disponibles = cantidad
    libro.save()
    context.libro = libro


@given('que el usuario "{nombre}" está autenticado')
def step_autenticar_usuario(context, nombre):
    """Marca el usuario como autenticado (simulación)"""
    username = nombre.lower().replace(' ', '_')
    context.usuario = Usuario.objects.get(username=username)
    context.usuario_autenticado = True


@when('solicita el préstamo del libro "{titulo}"')
def step_solicitar_prestamo(context, titulo):
    """Solicita un préstamo de libro"""
    libro = Libro.objects.get(titulo=titulo)
    try:
        context.prestamo = PrestamoService.crear_prestamo(context.usuario, libro)
        context.error = None
    except ValueError as e:
        context.error = str(e)
        context.prestamo = None


@when('el usuario "{nombre}" intenta solicitar un préstamo')
def step_intentar_prestamo(context, nombre):
    """Intenta solicitar un préstamo"""
    username = nombre.lower().replace(' ', '_')
    usuario = Usuario.objects.get(username=username)
    try:
        context.prestamo = PrestamoService.crear_prestamo(usuario, context.libro)
        context.error = None
    except ValueError as e:
        context.error = str(e)
        context.prestamo = None


@then('el préstamo se crea exitosamente')
def step_verificar_prestamo_creado(context):
    """Verifica que el préstamo fue creado"""
    assert context.prestamo is not None, "El préstamo no fue creado"
    assert context.prestamo.estado == 'activo', "El estado del préstamo no es activo"


@then('la fecha de vencimiento es 15 días después')
def step_verificar_fecha_vencimiento(context):
    """Verifica que la fecha de vencimiento es correcta"""
    fecha_esperada = timezone.now() + timedelta(days=15)
    diferencia = abs((context.prestamo.fecha_vencimiento - fecha_esperada).days)
    assert diferencia <= 1, f"La fecha de vencimiento no es 15 días después"


@then('el libro "{titulo}" tiene {cantidad:d} copias disponibles')
def step_verificar_copias_disponibles(context, titulo, cantidad):
    """Verifica el número de copias disponibles"""
    libro = Libro.objects.get(titulo=titulo)
    assert libro.copias_disponibles == cantidad, \
        f"Esperaba {cantidad} copias, pero hay {libro.copias_disponibles}"


@then('el usuario recibe confirmación')
def step_verificar_confirmacion(context):
    """Verifica que se envió confirmación (simulado)"""
    # En un sistema real, aquí verificaríamos que se envió un email
    assert context.prestamo is not None
    assert context.usuario is not None


@then('el sistema muestra el mensaje "{mensaje}"')
def step_verificar_mensaje_error(context, mensaje):
    """Verifica que se muestra un mensaje de error específico"""
    assert context.error is not None, "No se generó ningún error"
    assert mensaje in context.error, f"Esperaba '{mensaje}' en el error, pero obtuve '{context.error}'"


@then('se ofrece la opción de hacer una reserva')
def step_verificar_opcion_reserva(context):
    """Verifica que se ofrece la opción de reserva"""
    # En un sistema real, verificaríamos que el UI muestra el botón de reserva
    assert context.libro.copias_disponibles == 0


# Steps para devolución

@given('que el usuario "{nombre}" tiene un préstamo activo del libro "{titulo}"')
def step_crear_prestamo_activo(context, nombre, titulo):
    """Crea un préstamo activo"""
    username = nombre.lower().replace(' ', '_')
    usuario = Usuario.objects.get(username=username)
    libro = Libro.objects.get(titulo=titulo)
    
    context.prestamo = PrestamoService.crear_prestamo(usuario, libro)


@when('devuelve el libro antes de la fecha de vencimiento')
def step_devolver_libro_a_tiempo(context):
    """Devuelve el libro a tiempo"""
    context.prestamo_devuelto, context.multa = PrestamoService.devolver_libro(context.prestamo)


@then('el préstamo se marca como devuelto')
def step_verificar_prestamo_devuelto(context):
    """Verifica que el préstamo está marcado como devuelto"""
    context.prestamo.refresh_from_db()
    assert context.prestamo.estado == 'devuelto'


@then('no se genera ninguna multa')
def step_verificar_sin_multa(context):
    """Verifica que no hay multa"""
    assert context.multa is None


@then('el libro "{titulo}" tiene {cantidad:d} copias disponibles nuevamente')
def step_verificar_copias_restauradas(context, titulo, cantidad):
    """Verifica que las copias se restauraron"""
    libro = Libro.objects.get(titulo=titulo)
    assert libro.copias_disponibles == cantidad


# Steps para devolución con retraso

@given('que el usuario "{nombre}" tiene un préstamo vencido hace {dias:d} días')
def step_crear_prestamo_vencido(context, nombre, dias):
    """Crea un préstamo vencido"""
    username = nombre.lower().replace(' ', '_')
    usuario = Usuario.objects.get(username=username)
    
    # Crear préstamo con fecha de vencimiento en el pasado
    context.prestamo = Prestamo.objects.create(
        usuario=usuario,
        libro=context.libro,
        fecha_vencimiento=timezone.now() - timedelta(days=dias)
    )
    
    # Reducir copias disponibles
    context.libro.copias_disponibles -= 1
    context.libro.save()


@when('devuelve el libro')
def step_devolver_libro(context):
    """Devuelve el libro"""
    context.prestamo_devuelto, context.multa = PrestamoService.devolver_libro(context.prestamo)


@then('se genera una multa de ${monto:d} COP')
def step_verificar_multa_generada(context, monto):
    """Verifica que se generó la multa con el monto correcto"""
    assert context.multa is not None, "No se generó ninguna multa"
    assert int(context.multa.monto) == monto, \
        f"Esperaba multa de ${monto}, pero fue ${context.multa.monto}"


@then('el usuario queda bloqueado por multas')
def step_verificar_usuario_bloqueado(context):
    """Verifica que el usuario quedó bloqueado"""
    context.usuario.refresh_from_db()
    assert context.usuario.bloqueado_por_multas is True


# Steps para límite de préstamos

@given('que el usuario "{nombre}" tiene {cantidad:d} préstamos activos')
def step_crear_multiples_prestamos(context, nombre, cantidad):
    """Crea múltiples préstamos activos"""
    username = nombre.lower().replace(' ', '_')
    usuario = Usuario.objects.get(username=username)
    
    for i in range(cantidad):
        libro = Libro.objects.create(
            titulo=f'Libro Test {i}',
            autor='Autor Test',
            isbn=f'123456789012{i}',
            categoria='Test',
            editorial='Test',
            año_publicacion=2020,
            copias_disponibles=1
        )
        PrestamoService.crear_prestamo(usuario, libro)


@when('intenta solicitar un nuevo préstamo')
def step_intentar_nuevo_prestamo(context):
    """Intenta solicitar un nuevo préstamo"""
    try:
        context.prestamo = PrestamoService.crear_prestamo(context.usuario, context.libro)
        context.error = None
    except ValueError as e:
        context.error = str(e)
        context.prestamo = None


@then('no se crea el préstamo')
def step_verificar_prestamo_no_creado(context):
    """Verifica que el préstamo no fue creado"""
    assert context.prestamo is None, "El préstamo fue creado cuando no debería"
