import json
import os
import boto3
import pg8000.dbapi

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
    print("Iniciando consulta de estado de telemetría (API Read)...")
    
    try:
        # 1. Recuperar credenciales desde Secrets Manager
        secret = get_secret()
        db_user = secret.get('username', 'postgres')
        db_pass = secret.get('password')
        
        # 2. Variables de infraestructura de red
        db_host = os.environ.get("DB_HOST")
        db_name = os.environ.get("DB_NAME", "db_iotrust_telemetry")
        db_port = int(os.environ.get("DB_PORT", 5432))
        
        print(f"Conectando a la base de datos '{db_name}'...")
        
        # 3. Conexión nativa con pg8000
        conn = pg8000.dbapi.connect(
            host=db_host,
            database=db_name,
            user=db_user,
            password=db_pass,
            port=db_port,
            timeout=5
        )
        
        cursor = conn.cursor()
        
        query = """
            SELECT 
                technician_id, 
                task_id, 
                latitude, 
                longitude, 
                inside_zone, 
                status, 
                notes, 
                created_at AT TIME ZONE 'UTC' as timestamp
            FROM telemetry_data 
            WHERE (technician_id, created_at) IN (
                SELECT technician_id, MAX(created_at) 
                FROM telemetry_data 
                GROUP BY technician_id
            );
        """
        
        cursor.execute(query)
        
        columns = [desc[0] for desc in cursor.description]
        records = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        cursor.close()
        conn.close()
        
        # Imprimimos en CloudWatch para verificar que la data salió bien antes de enviarla
        print(f"Registros obtenidos con éxito: {len(records)}")
        
        # 4. Retorno con formato ultra-estricto para API Gateway Proxy
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
                "Access-Control-Allow-Methods": "GET,OPTIONS"
            },
            "body": json.dumps(records, default=str)
        }
        
    except Exception as e:
        print(f"💥 Error crítico en API Read (pg8000): {str(e)}")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"error": "Internal Server Error", "details": str(e)})
        }