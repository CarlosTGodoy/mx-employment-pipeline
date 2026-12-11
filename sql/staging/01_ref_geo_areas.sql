-- Reference table: INEGI geographic codes -> names.
-- '00' is the national total; '01'..'32' are the 32 states.
-- New columns: add them here AND as ALTER TABLE ... ADD COLUMN IF NOT EXISTS below,
-- because CREATE TABLE IF NOT EXISTS skips tables that already exist.
CREATE TABLE IF NOT EXISTS staging.ref_geo_areas (
    geo_code   TEXT PRIMARY KEY,
    geo_name   TEXT NOT NULL,
    geo_level  TEXT NOT NULL CHECK (geo_level IN ('national', 'state'))
);

DELETE FROM staging.ref_geo_areas;

INSERT INTO staging.ref_geo_areas (geo_code, geo_name, geo_level) VALUES
    ('00', 'Nacional', 'national'),
    ('01', 'Aguascalientes', 'state'),
    ('02', 'Baja California', 'state'),
    ('03', 'Baja California Sur', 'state'),
    ('04', 'Campeche', 'state'),
    ('05', 'Coahuila de Zaragoza', 'state'),
    ('06', 'Colima', 'state'),
    ('07', 'Chiapas', 'state'),
    ('08', 'Chihuahua', 'state'),
    ('09', 'Ciudad de México', 'state'),
    ('10', 'Durango', 'state'),
    ('11', 'Guanajuato', 'state'),
    ('12', 'Guerrero', 'state'),
    ('13', 'Hidalgo', 'state'),
    ('14', 'Jalisco', 'state'),
    ('15', 'México', 'state'),
    ('16', 'Michoacán de Ocampo', 'state'),
    ('17', 'Morelos', 'state'),
    ('18', 'Nayarit', 'state'),
    ('19', 'Nuevo León', 'state'),
    ('20', 'Oaxaca', 'state'),
    ('21', 'Puebla', 'state'),
    ('22', 'Querétaro', 'state'),
    ('23', 'Quintana Roo', 'state'),
    ('24', 'San Luis Potosí', 'state'),
    ('25', 'Sinaloa', 'state'),
    ('26', 'Sonora', 'state'),
    ('27', 'Tabasco', 'state'),
    ('28', 'Tamaulipas', 'state'),
    ('29', 'Tlaxcala', 'state'),
    ('30', 'Veracruz de Ignacio de la Llave', 'state'),
    ('31', 'Yucatán', 'state'),
    ('32', 'Zacatecas', 'state');
