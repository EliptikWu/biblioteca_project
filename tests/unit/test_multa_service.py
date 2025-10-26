"""
Tests unitarios para el servicio de Multas (TDD)
"""
import pytest
from django.utils import timezone
from datetime import timedelta
from biblioteca.models import Usuario, Libro, Prestamo, Multa
from biblioteca.services import MultaService


@pytest.mark.django_db
class TestMultaService:
    """Tests para MultaService"""
    
    def test_calcular_monto_multa(self):
        """
        Given: Diferentes días de retraso
        When: Se calcula el monto de la multa
        Then: Se calcula correctamente ($1,000 por día, máximo $50,000)
        """
        # 1 día = $1,000
        assert Multa.calcular_monto(1) == 1000
        
        # 10 días = $10,000
        assert Multa.calcular_monto(10) == 10000
        
        # 50 días = $50,000 (máximo)
        assert Multa.calcular_monto(50) == 50000
        
        # 100 días = $50,000 (máximo, no puede exceder)
        assert Multa.calcular_monto(100) == 50000
    
    def test_generar_multa_por_retraso(self):
        """
        Given: Un préstamo con retraso
        When: Se genera la multa
        Then: La multa se crea correctamente
              Y el usuario queda bloqueado
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='raul',
            password='test123',
            bloqueado_por_multas=False
        )
        libro = Libro.objects.create(
            titulo='Libro Test',
            autor='Autor',
            isbn='1234567890123',
            categoria='Test',
            editorial='Test',
            año_publicacion=2020
        )
        prestamo = Prestamo.objects.create(
            usuario=usuario,
            libro=libro,
            fecha_vencimiento=timezone.now() - timedelta(days=7)
        )
        
        # Act
        multa = MultaService.generar_multa(prestamo, dias_retraso=7)
        
        # Assert
        assert multa.monto == 7000
        assert multa.dias_retraso == 7
        assert multa.estado == 'pendiente'
        assert multa.usuario == usuario
        assert multa.prestamo == prestamo
        
        # Verificar que el usuario quedó bloqueado
        usuario.refresh_from_db()
        assert usuario.bloqueado_por_multas is True
    
    def test_pagar_multa_desbloquea_usuario(self):
        """
        Given: Un usuario con una multa pendiente
        When: Se paga la multa
        Then: La multa se marca como pagada
              Y el usuario se desbloquea (si no tiene más multas)
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='isabel',
            password='test123',
            bloqueado_por_multas=True
        )
        libro = Libro.objects.create(
            titulo='Libro Test',
            autor='Autor',
            isbn='1234567890124',
            categoria='Test',
            editorial='Test',
            año_publicacion=2020
        )
        prestamo = Prestamo.objects.create(
            usuario=usuario,
            libro=libro
        )
        multa = Multa.objects.create(
            usuario=usuario,
            prestamo=prestamo,
            monto=5000,
            dias_retraso=5,
            estado='pendiente'
        )
        
        # Act
        usuario_actualizado = MultaService.pagar_multa(multa)
        
        # Assert
        multa.refresh_from_db()
        assert multa.estado == 'pagada'
        assert multa.fecha_pago is not None
        
        assert usuario_actualizado.bloqueado_por_multas is False
    
    def test_pagar_multa_no_desbloquea_si_hay_mas_multas(self):
        """
        Given: Un usuario con 2 multas pendientes
        When: Se paga una multa
        Then: El usuario sigue bloqueado porque tiene otra multa pendiente
        """
        # Arrange
        usuario = Usuario.objects.create_user(
            username='pablo',
            password='test123',
            bloqueado_por_multas=True
        )
        libro1 = Libro.objects.create(
            titulo='Libro 1',
            autor='Autor',
            isbn='1234567890125',
            categoria='Test',
            editorial='Test',
            año_publicacion=2020
        )
        libro2 = Libro.objects.create(
            titulo='Libro 2',
            autor='Autor',
            isbn='1234567890126',
            categoria='Test',
            editorial='Test',
            año_publicacion=2020
        )
        
        prestamo1 = Prestamo.objects.create(usuario=usuario, libro=libro1)
        prestamo2 = Prestamo.objects.create(usuario=usuario, libro=libro2)
        
        multa1 = Multa.objects.create(
            usuario=usuario,
            prestamo=prestamo1,
            monto=3000,
            dias_retraso=3
        )
        multa2 = Multa.objects.create(
            usuario=usuario,
            prestamo=prestamo2,
            monto=5000,
            dias_retraso=5
        )
        
        # Act - Pagar solo la primera multa
        usuario_actualizado = MultaService.pagar_multa(multa1)
        
        # Assert
        multa1.refresh_from_db()
        assert multa1.estado == 'pagada'
        
        # Usuario sigue bloqueado porque tiene multa2 pendiente
        assert usuario_actualizado.bloqueado_por_multas is True
