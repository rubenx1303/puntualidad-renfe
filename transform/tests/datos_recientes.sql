-- ERROR: la última foto del tiempo real tiene más de 3 días. La captura automática se ha parado.
select max(capturado) as ultima_foto
from {{ ref('brz_viajes_rt') }}
having max(capturado) < now() - interval 3 day
