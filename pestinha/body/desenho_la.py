"""O fio de lã: as cores do novelo e as voltas em torno do pet enrolado."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

LA = QColor("#e8577e")
LA_ESCURA = QColor("#a8325a")


def desenhar_enrolado(p, largura, altura, quanto):
    """Voltas de lã em volta do corpo do pet, centrado na origem. `quanto`: de 0 a 1."""
    p.save()
    p.setBrush(Qt.NoBrush)
    for k in range(round(7 * quanto)):
        p.setPen(QPen(LA if k % 2 else LA.lighter(120), 3.0, Qt.SolidLine, Qt.RoundCap))
        y, torto = altura * (-0.36 + 0.12 * k), 9 if k % 2 else -9
        volta = QPainterPath(QPointF(-largura * 0.45, y - torto))
        volta.quadTo(QPointF(0, y + 16), QPointF(largura * 0.45, y + torto))
        p.drawPath(volta)
    p.restore()
