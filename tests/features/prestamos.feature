# language: es
Característica: Gestión de préstamos de libros
  Como usuario de la biblioteca
  Quiero poder solicitar préstamos de libros
  Para poder llevarlos a casa y leerlos

  Antecedentes:
    Dado que existe un usuario "Juan Pérez" con email "juan@example.com"
    Y existe un libro "Cien años de soledad" con ISBN "9780307474728"
    Y el libro "Cien años de soledad" tiene 3 copias disponibles

  Escenario: Préstamo exitoso de libro disponible
    Dado que el usuario "Juan Pérez" está autenticado
    Cuando solicita el préstamo del libro "Cien años de soledad"
    Entonces el préstamo se crea exitosamente
    Y la fecha de vencimiento es 15 días después
    Y el libro "Cien años de soledad" tiene 2 copias disponibles
    Y el usuario recibe confirmación

  Escenario: Intento de préstamo sin copias disponibles
    Dado que el libro "Cien años de soledad" tiene 0 copias disponibles
    Cuando el usuario "Juan Pérez" intenta solicitar un préstamo
    Entonces el sistema muestra el mensaje "No hay copias disponibles de este libro"
    Y se ofrece la opción de hacer una reserva

  Escenario: Devolución de libro a tiempo
    Dado que el usuario "Juan Pérez" tiene un préstamo activo del libro "Cien años de soledad"
    Cuando devuelve el libro antes de la fecha de vencimiento
    Entonces el préstamo se marca como devuelto
    Y no se genera ninguna multa
    Y el libro "Cien años de soledad" tiene 3 copias disponibles nuevamente

  Escenario: Devolución con retraso genera multa
    Dado que el usuario "Juan Pérez" tiene un préstamo vencido hace 5 días
    Cuando devuelve el libro
    Entonces se genera una multa de $5000 COP
    Y el usuario queda bloqueado por multas
    Y el préstamo se marca como devuelto

  Escenario: Usuario excede límite de préstamos
    Dado que el usuario "Juan Pérez" tiene 5 préstamos activos
    Y existe un libro "El Quijote" con 2 copias disponibles
    Cuando intenta solicitar un nuevo préstamo
    Entonces el sistema muestra el mensaje "Ha alcanzado el límite de préstamos simultáneos"
    Y no se crea el préstamo
