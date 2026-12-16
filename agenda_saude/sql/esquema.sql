CREATE TABLE IF NOT EXISTS consultas (
    id            INTEGER PRIMARY KEY,
    data          TEXT NOT NULL,   -- AAAA-MM-DD
    hora          TEXT NOT NULL,   -- HH:MM
    paciente_id   TEXT NOT NULL,
    medico        TEXT NOT NULL,
    especialidade TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('realizada', 'falta', 'cancelada')),
    -- Um médico não atende duas pessoas no mesmo horário.
    -- É isso que impede duplicar os dados ao importar a mesma planilha duas vezes.
    UNIQUE (data, hora, medico)
);

CREATE INDEX IF NOT EXISTS idx_consultas_data ON consultas (data);
