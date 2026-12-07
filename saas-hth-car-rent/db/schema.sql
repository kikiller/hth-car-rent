CREATE TABLE organizaciones (
  id SERIAL PRIMARY KEY,
  nombre TEXT NOT NULL UNIQUE
);

CREATE TABLE usuarios (
  id SERIAL PRIMARY KEY,
  org_id INT NOT NULL REFERENCES organizaciones(id),
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ('admin','capturista','lector'))
);

CREATE TABLE autos (
  id SERIAL PRIMARY KEY,
  org_id INT NOT NULL REFERENCES organizaciones(id),
  marca TEXT NOT NULL,
  modelo TEXT NOT NULL,
  placa TEXT NOT NULL,
  tarifa_dia NUMERIC(10,2) NOT NULL CHECK (tarifa_dia > 0),
  estado TEXT NOT NULL DEFAULT 'disponible'
    CHECK (estado IN ('disponible','rentado','mantenimiento')),
  UNIQUE (org_id, placa)
);

CREATE TABLE rentas (
  id SERIAL PRIMARY KEY,
  org_id INT NOT NULL REFERENCES organizaciones(id),
  auto_id INT NOT NULL REFERENCES autos(id),
  cliente_nombre TEXT NOT NULL,
  fecha_inicio DATE NOT NULL,
  fecha_fin DATE NOT NULL CHECK (fecha_fin >= fecha_inicio),
  estado TEXT NOT NULL DEFAULT 'activa' CHECK (estado IN ('activa','cerrada')),
  creada_por INT NOT NULL REFERENCES usuarios(id)
);