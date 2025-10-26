"""
Servicios de lógica de negocio del Sistema de Biblioteca Digital
"""
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q
from .models import Prestamo, Reserva, Multa, Libro, Usuario


class PrestamoService:
    """
    Servicio para gestionar préstamos de libros
    """
    
    @staticmethod
    def crear_prestamo(usuario, libro):
        """
        Crea un nuevo préstamo
        
        Args:
            usuario: Usuario que solicita el préstamo
            libro: Libro a prestar
            
        Returns:
            Prestamo: Objeto préstamo creado
            
        Raises:
            ValueError: Si no se puede crear el préstamo
        """
        # Validar que el usuario puede prestar
        if not usuario.puede_prestar():
            raise ValueError("El usuario no puede realizar préstamos")
        
        # Validar que hay copias disponibles
        if not libro.tiene_copias_disponibles():
            raise ValueError("No hay copias disponibles de este libro")
        
        # Crear el préstamo
        prestamo = Prestamo.objects.create(
            usuario=usuario,
            libro=libro
        )
        
        # Disminuir copias disponibles
        libro.copias_disponibles -= 1
        libro.save()
        
        return prestamo
    
    @staticmethod
    def devolver_libro(prestamo):
        """
        Procesa la devolución de un libro
        
        Args:
            prestamo: Préstamo a devolver
            
        Returns:
            tuple: (Prestamo, Multa o None)
        """
        if prestamo.estado == 'devuelto':
            raise ValueError("El libro ya fue devuelto")
        
        # Calcular días de retraso ANTES de marcar como devuelto
        dias_retraso = 0
        if timezone.now() > prestamo.fecha_vencimiento:
            dias_retraso = (timezone.now() - prestamo.fecha_vencimiento).days
        
        # Marcar como devuelto
        prestamo.fecha_devolucion = timezone.now()
        prestamo.estado = 'devuelto'
        prestamo.save()
        
        # Aumentar copias disponibles
        libro = prestamo.libro
        libro.copias_disponibles += 1
        libro.save()
        
        # Generar multa si hay retraso
        multa = None
        if dias_retraso > 0:
            multa = MultaService.generar_multa(prestamo, dias_retraso)
        
        # Notificar a siguiente en cola de reserva
        ReservaService.notificar_siguiente_en_cola(libro)
        
        return prestamo, multa
    
    @staticmethod
    def renovar_prestamo(prestamo):
        """
        Renueva un préstamo por 15 días más
        
        Args:
            prestamo: Préstamo a renovar
            
        Returns:
            Prestamo: Préstamo renovado
            
        Raises:
            ValueError: Si no se puede renovar
        """
        if prestamo.estado != 'activo':
            raise ValueError("Solo se pueden renovar préstamos activos")
        
        if prestamo.renovado:
            raise ValueError("El préstamo ya fue renovado una vez")
        
        # Verificar que no hay reservas pendientes
        hay_reservas = Reserva.objects.filter(
            libro=prestamo.libro,
            estado='pendiente'
        ).exists()
        
        if hay_reservas:
            raise ValueError("No se puede renovar, hay usuarios esperando este libro")
        
        # Renovar
        prestamo.fecha_vencimiento = timezone.now() + timedelta(days=15)
        prestamo.renovado = True
        prestamo.save()
        
        return prestamo


class ReservaService:
    """
    Servicio para gestionar reservas de libros
    """
    
    @staticmethod
    def crear_reserva(usuario, libro):
        """
        Crea una reserva para un libro no disponible
        
        Args:
            usuario: Usuario que reserva
            libro: Libro a reservar
            
        Returns:
            Reserva: Objeto reserva creado
        """
        # Verificar si el libro está disponible
        if libro.tiene_copias_disponibles():
            raise ValueError("El libro tiene copias disponibles, puede prestarlo directamente")
        
        # Calcular posición en la cola
        posicion = Reserva.objects.filter(
            libro=libro,
            estado='pendiente'
        ).count() + 1
        
        # Crear reserva
        reserva = Reserva.objects.create(
            usuario=usuario,
            libro=libro,
            posicion_cola=posicion
        )
        
        return reserva
    
    @staticmethod
    def notificar_siguiente_en_cola(libro):
        """
        Notifica al siguiente usuario en la cola cuando un libro está disponible
        
        Args:
            libro: Libro que está disponible
            
        Returns:
            Reserva o None: Reserva notificada
        """
        # Buscar primera reserva pendiente (FIFO)
        reserva = Reserva.objects.filter(
            libro=libro,
            estado='pendiente'
        ).order_by('fecha_reserva').first()
        
        if reserva:
            reserva.estado = 'disponible'
            reserva.fecha_disponible = timezone.now()
            reserva.fecha_expiracion = timezone.now() + timedelta(hours=48)
            reserva.save()
            
            # Aquí iría el código para enviar email/notificación
            # send_notification(reserva.usuario, f"El libro {libro.titulo} está disponible")
            
            return reserva
        
        return None
    
    @staticmethod
    def completar_reserva(reserva):
        """
        Completa una reserva (usuario retiró el libro)
        
        Args:
            reserva: Reserva a completar
            
        Returns:
            Prestamo: Préstamo creado
        """
        if reserva.estado != 'disponible':
            raise ValueError("Solo se pueden completar reservas disponibles")
        
        # Crear el préstamo
        prestamo = PrestamoService.crear_prestamo(reserva.usuario, reserva.libro)
        
        # Marcar reserva como completada
        reserva.estado = 'completada'
        reserva.save()
        
        return prestamo
    
    @staticmethod
    def cancelar_reservas_expiradas():
        """
        Cancela automáticamente reservas que expiraron (48 horas sin retirar)
        
        Returns:
            int: Número de reservas canceladas
        """
        reservas_expiradas = Reserva.objects.filter(
            estado='disponible',
            fecha_expiracion__lt=timezone.now()
        )
        
        count = 0
        for reserva in reservas_expiradas:
            reserva.estado = 'expirada'
            reserva.save()
            count += 1
            
            # Notificar al siguiente en la cola
            ReservaService.notificar_siguiente_en_cola(reserva.libro)
        
        return count


class MultaService:
    """
    Servicio para gestionar multas
    """
    
    @staticmethod
    def generar_multa(prestamo, dias_retraso):
        """
        Genera una multa por retraso
        
        Args:
            prestamo: Préstamo con retraso
            dias_retraso: Días de retraso
            
        Returns:
            Multa: Multa generada
        """
        monto = Multa.calcular_monto(dias_retraso)
        
        multa = Multa.objects.create(
            usuario=prestamo.usuario,
            prestamo=prestamo,
            monto=monto,
            dias_retraso=dias_retraso
        )
        
        # Bloquear usuario
        usuario = prestamo.usuario
        usuario.bloqueado_por_multas = True
        usuario.save()
        
        return multa
    
    @staticmethod
    def pagar_multa(multa):
        """
        Registra el pago de una multa
        
        Args:
            multa: Multa a pagar
            
        Returns:
            Usuario: Usuario desbloqueado si no tiene más multas
        """
        if multa.estado == 'pagada':
            raise ValueError("Esta multa ya fue pagada")
        
        # Marcar como pagada
        multa.estado = 'pagada'
        multa.fecha_pago = timezone.now()
        multa.save()
        
        # Verificar si el usuario tiene más multas pendientes
        usuario = multa.usuario
        multas_pendientes = Multa.objects.filter(
            usuario=usuario,
            estado='pendiente'
        ).exists()
        
        # Si no hay más multas, desbloquear usuario
        if not multas_pendientes:
            usuario.bloqueado_por_multas = False
            usuario.save()
        
        return usuario


class RecomendacionService:
    """
    Servicio para generar recomendaciones de libros
    """
    
    @staticmethod
    def recomendar_por_historial(usuario, limite=5):
        """
        Recomienda libros basándose en el historial del usuario
        
        Args:
            usuario: Usuario para quien recomendar
            limite: Número máximo de recomendaciones
            
        Returns:
            QuerySet: Libros recomendados
        """
        # Obtener categorías de libros que el usuario ha prestado
        categorias_leidas = Prestamo.objects.filter(
            usuario=usuario
        ).values_list('libro__categoria', flat=True).distinct()
        
        # Recomendar libros de esas categorías que el usuario no ha leído
        libros_leidos_ids = Prestamo.objects.filter(
            usuario=usuario
        ).values_list('libro_id', flat=True)
        
        recomendaciones = Libro.objects.filter(
            categoria__in=categorias_leidas
        ).exclude(
            id__in=libros_leidos_ids
        ).order_by('-copias_totales')[:limite]
        
        return recomendaciones
    
    @staticmethod
    def recomendar_por_categoria(categoria, limite=5):
        """
        Recomienda libros populares de una categoría
        
        Args:
            categoria: Categoría de libros
            limite: Número máximo de recomendaciones
            
        Returns:
            QuerySet: Libros recomendados
        """
        return Libro.objects.filter(
            categoria=categoria
        ).annotate(
            num_prestamos=Count('prestamos')
        ).order_by('-num_prestamos')[:limite]
    
    @staticmethod
    def libros_similares(libro, limite=5):
        """
        Encuentra libros similares (misma categoría y autor)
        
        Args:
            libro: Libro de referencia
            limite: Número máximo de recomendaciones
            
        Returns:
            QuerySet: Libros similares
        """
        return Libro.objects.filter(
            Q(categoria=libro.categoria) | Q(autor=libro.autor)
        ).exclude(
            id=libro.id
        )[:limite]
