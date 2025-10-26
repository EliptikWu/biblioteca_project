"""
Tests unitarios para el servicio de Préstamos (TDD)
"""
import pytest
from django.utils import timezone
from datetime import timedelta
from biblioteca.models import Usuario, Libro, Prestamo
from biblioteca.services import PrestamoService


@pytest.mark.django_db
class TestPrestamoService:
    """Tests para PrestamoService"""
    
    def test_crear_prestamo_exitoso(self):
        """
        Given: Un usuario activo y un libro con copias disponibles
        When: Se crea un préstamo
        Then: El préstamo se registra correctamente
              Y la cantidad de copias disponibles disminuye
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='juan',
            password='test123',
            rol='lector',
            activo=True
        )
        libro = Libro.objects.create(
            titulo='1984',
            autor='George Orwell',
            isbn='9780451524935',
            categoria='Ficción',
            editorial='Signet',
            año_publicacion=1949,
            copias_totales=3,
            copias_disponibles=3
        )
        
        # Act
        prestamo = PrestamoService.crear_prestamo(usuario, libro)
        
        # Assert
        assert prestamo is not None
        assert prestamo.usuario == usuario
        assert prestamo.libro == libro
        assert prestamo.estado == 'activo'
        
        # Verificar que disminuyó las copias
        libro.refresh_from_db()
        assert libro.copias_disponibles == 2
    
    def test_prestamo_sin_copias_disponibles(self):
        """
        Given: Un libro sin copias disponibles
        When: Se intenta crear un préstamo
        Then: Se lanza una excepción ValueError
              Y no se crea el préstamo
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='maria',
            password='test123',
            activo=True
        )
        libro = Libro.objects.create(
            titulo='El Quijote',
            autor='Cervantes',
            isbn='9788467003772',
            categoria='Clásicos',
            editorial='Espasa',
            año_publicacion=1605,
            copias_totales=1,
            copias_disponibles=0  # Sin copias
        )
        
        # Act & Assert
        with pytest.raises(ValueError, match="No hay copias disponibles"):
            PrestamoService.crear_prestamo(usuario, libro)
        
        # Verificar que no se creó el préstamo
        assert Prestamo.objects.count() == 0
    
    def test_usuario_excede_limite_prestamos(self):
        """
        Given: Un usuario con 5 préstamos activos (límite alcanzado)
        When: Intenta hacer un sexto préstamo
        Then: Se lanza una excepción ValueError
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='pedro',
            password='test123',
            limite_prestamos=5
        )
        
        # Crear 5 préstamos activos
        for i in range(5):
            libro = Libro.objects.create(
                titulo=f'Libro {i}',
                autor='Autor Test',
                isbn=f'123456789012{i}',
                categoria='Test',
                editorial='Test',
                año_publicacion=2020,
                copias_disponibles=1
            )
            PrestamoService.crear_prestamo(usuario, libro)
        
        # Intentar crear un sexto préstamo
        nuevo_libro = Libro.objects.create(
            titulo='Libro 6',
            autor='Autor Test',
            isbn='1234567890126',
            categoria='Test',
            editorial='Test',
            año_publicacion=2020,
            copias_disponibles=1
        )
        
        # Act & Assert
        with pytest.raises(ValueError, match="no puede realizar préstamos"):
            PrestamoService.crear_prestamo(usuario, nuevo_libro)
    
    def test_devolver_libro_sin_retraso(self):
        """
        Given: Un préstamo activo sin retraso
        When: Se devuelve el libro
        Then: El préstamo se marca como devuelto
              Y las copias disponibles aumentan
              Y no se genera multa
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='ana',
            password='test123'
        )
        libro = Libro.objects.create(
            titulo='Clean Code',
            autor='Robert Martin',
            isbn='9780132350884',
            categoria='Programación',
            editorial='Prentice Hall',
            año_publicacion=2008,
            copias_totales=2,
            copias_disponibles=2
        )
        
        prestamo = PrestamoService.crear_prestamo(usuario, libro)
        
        # Act
        prestamo_devuelto, multa = PrestamoService.devolver_libro(prestamo)
        
        # Assert
        assert prestamo_devuelto.estado == 'devuelto'
        assert prestamo_devuelto.fecha_devolucion is not None
        assert multa is None  # No debe haber multa
        
        libro.refresh_from_db()
        assert libro.copias_disponibles == 2  # Volvió a 2
    
    def test_devolver_libro_con_retraso_genera_multa(self):
        """
        Given: Un préstamo con 5 días de retraso
        When: Se devuelve el libro
        Then: Se genera una multa de $5,000 COP
              Y el usuario queda bloqueado
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='carlos',
            password='test123'
        )
        libro = Libro.objects.create(
            titulo='Python Crash Course',
            autor='Eric Matthes',
            isbn='9781593279288',
            categoria='Programación',
            editorial='No Starch Press',
            año_publicacion=2019,
            copias_disponibles=1
        )
        
        # Crear préstamo con fecha vencida (hace 5 días)
        prestamo = Prestamo.objects.create(
            usuario=usuario,
            libro=libro,
            fecha_vencimiento=timezone.now() - timedelta(days=5)
        )
        libro.copias_disponibles = 0
        libro.save()
        
        # Act
        prestamo_devuelto, multa = PrestamoService.devolver_libro(prestamo)
        
        # Assert
        assert multa is not None
        assert multa.monto == 5000  # $1,000 x 5 días
        assert multa.dias_retraso == 5
        assert multa.estado == 'pendiente'
        
        usuario.refresh_from_db()
        assert usuario.bloqueado_por_multas is True
    
    def test_renovar_prestamo_exitoso(self):
        """
        Given: Un préstamo activo sin renovar y sin reservas pendientes
        When: Se renueva el préstamo
        Then: La fecha de vencimiento se extiende 15 días
              Y el préstamo se marca como renovado
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='lucia',
            password='test123'
        )
        libro = Libro.objects.create(
            titulo='El código Da Vinci',
            autor='Dan Brown',
            isbn='9780307474278',
            categoria='Thriller',
            editorial='Doubleday',
            año_publicacion=2003,
            copias_disponibles=1
        )
        
        prestamo = PrestamoService.crear_prestamo(usuario, libro)
        fecha_vencimiento_original = prestamo.fecha_vencimiento
        
        # Act
        prestamo_renovado = PrestamoService.renovar_prestamo(prestamo)
        
        # Assert
        assert prestamo_renovado.renovado is True
        assert prestamo_renovado.fecha_vencimiento > fecha_vencimiento_original
    
    def test_no_puede_renovar_si_ya_fue_renovado(self):
        """
        Given: Un préstamo que ya fue renovado una vez
        When: Se intenta renovar nuevamente
        Then: Se lanza una excepción ValueError
        """
        # Arrange
        usuario = Usuario.objects.create_user(username='sofia', password='test123')
        libro = Libro.objects.create(
            titulo='Libro Test',
            autor='Autor Test',
            isbn='1234567890123',
            categoria='Test',
            editorial='Test',
            año_publicacion=2020,
            copias_disponibles=1
        )
        
        prestamo = PrestamoService.crear_prestamo(usuario, libro)
        PrestamoService.renovar_prestamo(prestamo)  # Primera renovación
        
        # Act & Assert
        with pytest.raises(ValueError, match="ya fue renovado"):
            PrestamoService.renovar_prestamo(prestamo)  # Intento de segunda renovación
