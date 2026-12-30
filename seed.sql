INSERT INTO companies (
    company_name,
    board_token,
    platform
)
VALUES
    -- Greenhouse
    ('Trust Bank', 'trustbank', 'greenhouse'),
    ('Agoda', 'agoda', 'greenhouse'),
    ('Schonfeld', 'schonfeld', 'greenhouse'),
    ('Marshall Wace', 'mwinternshipprogram', 'greenhouse'),
    ('Virtu Financial', 'virtu', 'greenhouse'),
    ('Amperesand', 'amperesand', 'greenhouse'),

    -- Ashby
    ('BlockTech', 'blocktech', 'ashby'),
    ('Airwallex', 'airwallex', 'ashby'),
    ('Simular', 'simular', 'ashby'),

    -- Lever
    ('CSIT', 'csit', 'lever')

ON CONFLICT (platform, board_token)
DO NOTHING;