import json
import os
import boto3
import psycopg2

def get_secret():
    secret_name = os.environ.get("SECRET_ARN")
    region_name = "us-east-1"
    session = boto3.session.Session()
    client = session.client(service_name='secretsmanager', region_name=region_name)
    try:
        response = client.get_secret_value(SecretId=secret_name)
        return json.loads(response['SecretString'])
    except Exception as e:
        print(f"Error obteniendo el secreto: {str(e)}")
        raise e

def lambda_handler(event, context):
    # =========================================================================
    # PRE-PARSEO SEGURO DE SEGURIDAD (Para auditoría forense en CloudWatch)
    # =========================================================================
    try:
        body = json.loads(event['body']) if 'body' in event and isinstance(event['body'], str) else (event.get('body') or event)
        log_tech_id = body.get('technician_id', 0)
        log_task_id = body.get('task_id', 'UNKNOWN')
        log_notes = body.get('notes', '')
    except Exception:
        log_tech_id, log_task_id, log_notes = 0, 'MALFORMED_JSON', 'No se pudo parsear el body entrante'

    # =========================================================================
    # VÍNCULO DE SEGURIDAD PERIMETRAL (FIREWALL DE DISPOSITIVOS)
    # =========================================================================
    headers = event.get('headers', {})
    token = headers.get('x-iotrust-token') 
    
    SECRET_TOKEN = "EHnzwpYkkz8duUpyyc87j8aS1JIkc3Xt7rrlmkko"
    
    if token != SECRET_TOKEN:
        # Generamos el payload estructurado para CloudWatch Insights del rechazo
        log_payload_denied = {
            "technician_id": int(log_tech_id),
            "task_id": str(log_task_id),
            "status": "DENIED",
            "notes": f"Intento no autorizado. {log_notes}".strip()
        }
        print(json.dumps(log_payload_denied)) # Registro nativo en el buffer de logs
        
        return {
            "statusCode": 401,
            "headers": { "Content-Type": "application/json" },
            "body": json.dumps({
                "status": "Unauthorized",
                "message": "Invalid or missing IoTRust Token. Access Denied."
            })
        }
    # =========================================================================

    # PROCESAMIENTO AUTORIZADO DE TELEMETRÍA
    try:
        body = json.loads(event['body']) if 'body' in event and isinstance(event['body'], str) else (event.get('body') or event)
        task_id = body['task_id']
        technician_id = body['technician_id']
        status = body['status']
        latitude = float(body['latitude'])
        longitude = float(body['longitude'])
        notes = body.get('notes', '')
    except Exception as e:
        return {'statusCode': 400, 'body': json.dumps({'status': 'Error', 'message': f'JSON malformado: {str(e)}'})}
    
    try:
        # Obtenemos las credenciales del secreto
        secret = get_secret()
        
        # Conectamos usando las variables de entorno de red + las credenciales del secreto
        conn = psycopg2.connect(
            host=os.environ.get("DB_HOST"),
            database=os.environ.get("DB_NAME", "db_iotrust_telemetry"),
            user=secret.get('username', 'postgres'),
            password=secret.get('password'),
            port=int(os.environ.get("DB_PORT", 5432))
        )
        幕_zone_query = """
            SELECT EXISTS (
                SELECT 1 
                FROM allowed_zones 
                WHERE ST_Contains(geom, ST_SetSRID(ST_MakePoint(%s, %s), 4326))
            );
        """
        cur = conn.cursor()
        cur.execute(幕_zone_query, (float(longitude), float(latitude)))
        inside_zone = cur.fetchone()[0]
        
        insert_query = """
            INSERT INTO telemetry_data (task_id, technician_id, status, latitude, longitude, inside_zone, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
        """
        cur.execute(insert_query, (task_id, int(technician_id), status, latitude, longitude, inside_zone, notes))
        conn.commit()
        
        cur.close()
        conn.close()
        
        status_msg = "IoTRust_Inside_Zone" if inside_zone else "IoTRust_OUTSIDE_ZONE_WARNING"
        
        # Generamos el payload estructurado para CloudWatch Insights del procesamiento exitoso
        log_payload_success = {
            "technician_id": int(technician_id),
            "task_id": str(task_id),
            "status": "AUTHORIZED",
            "notes": f"{status_msg} | {notes}".strip()
        }
        print(json.dumps(log_payload_success)) # Registro nativo en el buffer de logs

        return {
            'statusCode': 200,
            "headers": { "Content-Type": "application/json" },
            'body': json.dumps({
                'status': status_msg,
                'calculated_inside': bool(inside_zone),
                'records_affected': 1
            })
        }
    except Exception as e:
        print(f"Error en ejecucion: {str(e)}")
        return {'statusCode': 500, 'body': json.dumps({'status': 'Error', 'message': f'Fallo al registrar telemetria: {str(e)}'})}