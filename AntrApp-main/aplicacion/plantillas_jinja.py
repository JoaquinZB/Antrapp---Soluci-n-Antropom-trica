from fastapi.templating import Jinja2Templates

from .configuracion import DIRECTORIO_PLANTILLAS, NOMBRE_APP, SUBTITULO_APP, VERSION_APP
from .dominio.catalogos import ECUACIONES, SITIOS_PLIEGUE

plantillas = Jinja2Templates(directory=str(DIRECTORIO_PLANTILLAS))
plantillas.env.globals.update(
    nombre_app=NOMBRE_APP,
    subtitulo_app=SUBTITULO_APP,
    version_app=VERSION_APP,
    sitios_pliegue=SITIOS_PLIEGUE,
    ecuaciones=ECUACIONES,
)
