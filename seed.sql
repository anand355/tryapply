INSERT INTO companies (company_name, board_token)
VALUES
    ('Trust Bank', 'trustbank'),
    ('Agoda', 'agoda'),
    ('Schonfeld', 'schonfeld')
ON CONFLICT (board_token)
DO NOTHING;