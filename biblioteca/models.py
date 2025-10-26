"""
Modelos del Sistema de Biblioteca Digital
"""
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta


class Usuario(AbstractUser):
    """
    Usuario del sistema (estudiantes, bibliotecarios, administradores)
    """
    ROLES = [
        ('lector', 'Lector'),
        ('bibliotecario', 'Bibliotecario'),
        ('admin', 'Administrador'),
    ]
    
    rol = models.CharField(max_length=20, choices=ROLES, default='lector')
    activo = models.BooleanField(default=True)
    bloqueado_por_multas = models.BooleanField(default=False)
    limite_prestamos = models.IntegerField(default=5)
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
    
    def puede_prestar(self):
        """Verifica si el usuario puede realizar préstamos"""
        if not self.activo:
            return False
        if self.bloqueado_por_multas:
            return False
        prestamos_activos = self.prestamos.filter(estado='activo').count()
        return prestamos_activos < self.limite_prestamos
    
    def __str__(self):
        return f"{self.username} ({self.get_rol_display()})"


class Libro(models.Model):
    """
    Libro disponible en la biblioteca
    """
    titulo = models.CharField(max_length=200)
    autor = models.CharField(max_length=200)
    isbn = models.CharField(max_length=13, unique=True)
    categoria = models.CharField(max_length=100)
    editorial = models.CharField(max_length=100)
    año_publicacion = models.IntegerField()
    copias_totales = models.IntegerField(default=1)
    copias_disponibles = models.IntegerField(default=1)
    
    class Meta:
        verbose_name = 'Libro'
        verbose_name_plural = 'Libros'
    
    def tiene_copias_disponibles(self):
        """Verifica si hay copias disponibles"""
        return self.copias_disponibles > 0
    
    def __str__(self):
        return f"{self.titulo} - {self.autor}"


class Prestamo(models.Model):
    """
    Préstamo de un libro a un usuario
    """
    ESTADOS = [
        ('activo', 'Activo'),
        ('devuelto', 'Devuelto'),
        ('vencido', 'Vencido'),
    ]
    
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='prestamos')
    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, related_name='prestamos')
    fecha_prestamo = models.DateTimeField(auto_now_add=True)
    fecha_vencimiento = models.DateTimeField()
    fecha_devolucion = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='activo')
    renovado = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'Préstamo'
        verbose_name_plural = 'Préstamos'
    
    def save(self, *args, **kwargs):
        """Al crear, establece fecha de vencimiento a 15 días si no existe"""
        if not self.pk and not self.fecha_vencimiento:  # Solo al crear y si no tiene fecha
            self.fecha_vencimiento = timezone.now() + timedelta(days=15)
        super().save(*args, **kwargs)
    
    def esta_vencido(self):
        """Verifica si el préstamo está vencido"""
        if self.estado == 'devuelto':
            return False
        return timezone.now() > self.fecha_vencimiento
    
    def dias_retraso(self):
        """Calcula días de retraso"""
        if not self.esta_vencido():
            return 0
        if self.fecha_devolucion:
            dias = (self.fecha_devolucion - self.fecha_vencimiento).days
        else:
            dias = (timezone.now() - self.fecha_vencimiento).days
        return max(0, dias)
    
    def __str__(self):
        return f"{self.usuario.username} - {self.libro.titulo} ({self.estado})"


class Reserva(models.Model):
    """
    Reserva de un libro no disponible
    """
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('disponible', 'Disponible'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada'),
        ('expirada', 'Expirada'),
    ]
    
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='reservas')
    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, related_name='reservas')
    fecha_reserva = models.DateTimeField(auto_now_add=True)
    fecha_disponible = models.DateTimeField(null=True, blank=True)
    fecha_expiracion = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    posicion_cola = models.IntegerField(default=0)
    
    class Meta:
        verbose_name = 'Reserva'
        verbose_name_plural = 'Reservas'
        ordering = ['fecha_reserva']
    
    def esta_expirada(self):
        """Verifica si la reserva expiró (48 horas desde que estuvo disponible)"""
        if self.estado != 'disponible':
            return False
        if not self.fecha_expiracion:
            return False
        return timezone.now() > self.fecha_expiracion
    
    def __str__(self):
        return f"{self.usuario.username} - {self.libro.titulo} ({self.estado})"


class Multa(models.Model):
    """
    Multa por retraso en devolución
    """
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('pagada', 'Pagada'),
    ]
    
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='multas')
    prestamo = models.OneToOneField(Prestamo, on_delete=models.CASCADE, related_name='multa')
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    dias_retraso = models.IntegerField()
    fecha_generacion = models.DateTimeField(auto_now_add=True)
    fecha_pago = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    
    # Multa: $1,000 COP por día, máximo $50,000 COP
    MULTA_POR_DIA = 1000
    MULTA_MAXIMA = 50000
    
    class Meta:
        verbose_name = 'Multa'
        verbose_name_plural = 'Multas'
    
    @classmethod
    def calcular_monto(cls, dias_retraso):
        """Calcula el monto de la multa"""
        monto = dias_retraso * cls.MULTA_POR_DIA
        return min(monto, cls.MULTA_MAXIMA)
    
    def __str__(self):
        return f"Multa {self.usuario.username} - ${self.monto} ({self.estado})"
