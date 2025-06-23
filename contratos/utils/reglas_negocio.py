import re


def validar_reglas_negocio(yaml_dict: dict) -> list:
    errores = []
    if not isinstance(yaml_dict, dict):
        return ["El YAML debe ser un diccionario válido"]

    # 1. Nombre del API (máx 100, min 10, solo letras/números/espacios)
    nombre = yaml_dict.get("info", {}).get("title", "")
    if not (10 <= len(nombre) <= 100):
        errores.append("❌ El nombre del API debe tener entre 10 y 100 caracteres.")
    if not re.match(r'^[a-zA-Z0-9\s]+$', nombre):
        errores.append("❌ El nombre del API solo debe contener  letras, números y espacios.")

    # 2. Título inicia con mayúscula
    if nombre and not nombre[0].isupper():
        errores.append("❌ El título del API debe comenzar con mayúscula.")

    # # 3. Versión en formato vX.Y
    # version = api.get("info", {}).get("version", "")
    # if not re.match(r'^v?\d+\.\d+$', version):
    #     errores.append("❌ La versión debe seguir el formato v[major].[minor].")

    # 4. Descripción (30-1000 caracteres, sin lenguaje ofensivo)
    descripcion = yaml_dict.get("info", {}).get("description", "")
    if not (30 <= len(descripcion) <= 1000):
        errores.append("❌ La descripción debe tener entre 30 y 1000 caracteres.")
    if any(palabra in descripcion.lower() for palabra in ["idiota", "mierda", "puta"]):  # ejemplo
        errores.append("❌ La descripción contiene lenguaje ofensivo.")

    # 5. Host válido
    if not re.match(r'^[a-zA-Z0-9.-]+(?:\:\d+)?$', yaml_dict.get("host", "")):
        errores.append("❌ El campo host no es un dominio válido.")

    # 6. BasePath empieza con /
    if not yaml_dict.get("basePath", "").startswith("/"):
        errores.append("❌ El basePath debe comenzar con '/'.")

    # 7. HTTPS obligatorio
    if "https" not in yaml_dict.get("schemes", []):
        errores.append("❌ El API debe soportar HTTPS.")

    # 8. Produces incluye application/json
    if "application/json" not in yaml_dict.get("produces", []):
        errores.append("❌ Debe producir application/json.")

    # 9. Seguridad tipo Bearer
    if "Bearer" not in yaml_dict.get("securityDefinitions", {}):
        errores.append("❌ Falta esquema de autenticación Bearer.")

    # 10. Cada path debe tener códigos 200, 400, 401, 500 y resumen/descripción
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, detalles in methods.items():
            summary = detalles.get("summary", "")
            description = detalles.get("description", "")
            responses = detalles.get("responses", {})
            security = detalles.get("security", [])

            if len(summary) > 120:
                errores.append(f"❌ El resumen en {path} es muy largo.")
            if len(description.split()) < 20:
                errores.append(f"❌ La descripción en {path} es muy corta.")
            for code in ["200", "400", "401", "500"]:
                if code not in responses:
                    errores.append(f"❌ Falta respuesta {code} en {path}.")
            if not security:
                errores.append(f"❌ Falta seguridad declarada en {path}.")

    # 11. Todas las operaciones deben tener respuestas definidas (responses)

    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if "responses" not in operation:
                errores.append(f"❌ La operación {method.upper()} en {path} no tiene respuestas definidas.")

    # 12. Todas las respuestas 200 deben tener un esquema de ejemplo
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            responses = operation.get("responses", {})
            if "200" in responses:
                if "examples" not in responses["200"]:
                    errores.append(f"❌ La respuesta 200 de {method.upper()} en {path} debe incluir ejemplos.")

    # 13. Cada método debe incluir la propiedad 'summary'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if not operation.get("summary"):
                errores.append(f"❌ La operación {method.upper()} en {path} debe incluir un summary.")

    # 14. El campo produces debe incluir application/json
    produces = yaml_dict.get("produces", [])
    if "application/json" not in produces:
        errores.append("❌ El campo 'produces' debe incluir 'application/json'.")

    # 15. Todas las operaciones deben especificar 'tags'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if not operation.get("tags"):
                errores.append(f"❌ La operación {method.upper()} en {path} debe tener al menos un tag.")

    # 16. Todas las operaciones deben tener seguridad si está definida globalmente
    if "security" in yaml_dict:
        for path, methods in yaml_dict.get("paths", {}).items():
            for method, operation in methods.items():
                if "security" not in operation:
                    errores.append(f"❌ La operación {method.upper()} en {path} no incluye definiciones de seguridad.")

    # 17. Las definiciones deben tener ejemplos (en definitions)
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "properties" in def_val:
            for prop_key, prop_val in def_val["properties"].items():
                if "example" not in prop_val:
                    errores.append(f"❌ La propiedad '{prop_key}' en la definición '{def_key}' debe tener un ejemplo.")

    # 18. Las propiedades deben tener descripciones
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "properties" in def_val:
            for prop_key, prop_val in def_val["properties"].items():
                if "description" not in prop_val:
                    errores.append(
                        f"❌ La propiedad '{prop_key}' en la definición '{def_key}' debe tener una descripción.")

    # 19. Validar que las respuestas de error 400, 401, 404 y 500 tengan ejemplos
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "401", "404", "500"]:
                if code in operation.get("responses", {}):
                    resp = operation["responses"][code]
                    if "examples" not in resp:
                        errores.append(f"❌ La respuesta {code} de {method.upper()} en {path} debe tener un ejemplo.")

    # 20. Las definiciones no deben contener propiedades vacías
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "properties" in def_val and not def_val["properties"]:
            errores.append(f"❌ La definición '{def_key}' no debe tener propiedades vacías.")

    # 21. Las definiciones deben usar types válidos (string, integer, boolean, object, array)
    tipos_validos = {"string", "integer", "boolean", "object", "array", "number"}
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "properties" in def_val:
            for prop_key, prop_val in def_val["properties"].items():
                tipo = prop_val.get("type")
                if tipo and tipo not in tipos_validos:
                    errores.append(
                        f"❌ El tipo '{tipo}' de la propiedad '{prop_key}' en la definición '{def_key}' no es válido.")

    # 22. Todas las respuestas deben tener una descripción
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for resp_code, resp_val in operation.get("responses", {}).items():
                if not resp_val.get("description"):
                    errores.append(f"❌ La respuesta {resp_code} de {method.upper()} en {path} no tiene descripción.")

    # 23. Validar que cada tag usado esté documentado en el campo 'tags'
    tags_definidos = set(tag.get("name") for tag in yaml_dict.get("tags", []))
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for tag in operation.get("tags", []):
                if tag not in tags_definidos:
                    errores.append(
                        f"❌ El tag '{tag}' usado en {method.upper()} {path} no está documentado en el campo 'tags'.")

    # 24. Todas las operaciones deben tener una descripción
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if "description" not in operation or not operation["description"].strip():
                errores.append(f"❌ La operación {method.upper()} en {path} debe tener una descripción.")

    # 25. No deben haber rutas duplicadas
    rutas = yaml_dict.get("paths", {}).keys()
    if len(rutas) != len(set(rutas)):
        errores.append("❌ Existen rutas duplicadas en el archivo YAML.")

    # 26. Las definiciones de error deben incluir campos estándar: codigo, mensaje, folio
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "error" in def_key.lower() and "properties" in def_val:
            campos = def_val["properties"].keys()
            for esperado in ["codigo", "mensaje", "folio"]:
                if esperado not in campos:
                    errores.append(f"❌ La definición de error '{def_key}' no contiene el campo requerido '{esperado}'.")

    # 27. No debe haber operaciones sin método HTTP válido
    metodos_validos = {"get", "post", "put", "delete", "patch", "options", "head"}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method in methods:
            if method.lower() not in metodos_validos:
                errores.append(f"❌ El método '{method}' en {path} no es un método HTTP válido.")

    # 28. El API debe tener al menos una ruta definida
    if not yaml_dict.get("paths"):
        errores.append("❌ El API debe tener al menos una ruta definida en 'paths'.")

    # 29. Los esquemas referenciados ($ref) deben estar definidos
    def_refs = yaml_dict.get("definitions", {}).keys()
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                schema = param.get("schema", {})
                ref = schema.get("$ref", "")
                if ref and not ref.split("/")[-1] in def_refs:
                    errores.append(f"❌ La referencia {ref} en {method.upper()} {path} no está definida.")

    # 30. Las definiciones no deben tener campos fuera del estándar de OpenAPI
    campos_validos_def = {"type", "properties", "required", "description", "example", "items"}
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for campo in def_val.keys():
            if campo not in campos_validos_def:
                errores.append(f"❌ La definición '{def_key}' contiene un campo inválido: '{campo}'.")

    # 31. Validar que los parámetros en header tengan descripción
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "header" and not param.get("description"):
                    errores.append(
                        f"❌ El parámetro de header '{param.get('name')}' en {method.upper()} {path} no tiene descripción.")

    # 32. Validar que los parámetros requeridos tengan un valor por default si aplica
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("required") and "default" not in param:
                    errores.append(
                        f"❌ El parámetro requerido '{param.get('name')}' en {method.upper()} {path} no tiene valor por default.")

    # 33. Los parámetros 'in: body' deben tener esquema definido
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "body" and "schema" not in param:
                    errores.append(f"❌ El parámetro body en {method.upper()} {path} no tiene definido un esquema.")

    # 34. Validar que los campos tipo array tengan definido 'items'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "properties" in def_val:
            for prop_key, prop_val in def_val["properties"].items():
                if prop_val.get("type") == "array" and "items" not in prop_val:
                    errores.append(
                        f"❌ La propiedad '{prop_key}' en la definición '{def_key}' es un array sin 'items' definido.")

    # 35. Validar que todas las operaciones usen HTTPS como esquema
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if "schemes" in operation and "https" not in operation["schemes"]:
                errores.append(f"❌ La operación {method.upper()} en {path} no especifica uso de 'https' en 'schemes'.")

    # 36. Validar que todos los headers tengan nombres en minúsculas con guiones
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "header":
                    nombre = param.get("name", "")
                    if nombre.lower() != nombre or "_" in nombre:
                        errores.append(
                            f"❌ El nombre del header '{nombre}' en {method.upper()} {path} debe estar en minúsculas y usar guiones en lugar de guiones bajos.")

    # 37. Validar que cada definición de error tenga 'info' y 'detalles'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "error" in def_key.lower() and "properties" in def_val:
            props = def_val["properties"]
            for campo in ["info", "detalles"]:
                if campo not in props:
                    errores.append(f"❌ La definición de error '{def_key}' debe contener el campo '{campo}'.")

    # 38. Validar que las respuestas de error tengan estructura consistente con las definiciones
    definiciones_error = [k for k in yaml_dict.get("definitions", {}) if "error" in k.lower()]
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "401", "404", "500"]:
                if code in operation.get("responses", {}):
                    schema = operation["responses"][code].get("schema", {})
                    ref = schema.get("$ref", "")
                    if ref:
                        def_name = ref.split("/")[-1]
                        if def_name not in definiciones_error:
                            errores.append(
                                f"❌ La respuesta {code} en {method.upper()} {path} hace referencia a '{def_name}' que no parece una definición de error estándar.")

    # 39. El título del API no debe contener caracteres especiales como !@#$
    if any(c in nombre for c in "!@#$%^&*()+=[]{}|;:'\",?/ "):
        errores.append("❌ El título del API contiene caracteres especiales no permitidos.")

    # 40. El título del API no debe repetir la palabra 'API' más de una vez
    if nombre.lower().count("api") > 1:
        errores.append("❌ El título del API no debe contener la palabra 'API' más de una vez.")

    # 41. La versión no debe contener letras si ya inicia con 'v'
    if version.lower().startswith("v") and not re.match(r'^v\d+\.\d+$', version):
        errores.append("❌ La versión no debe contener letras adicionales si ya inicia con 'v'.")

    # 42. Validar que no existan definiciones duplicadas
    nombres_definiciones = list(yaml_dict.get("definitions", {}).keys())
    if len(nombres_definiciones) != len(set(nombres_definiciones)):
        errores.append("❌ Existen definiciones duplicadas en el esquema.")

    # 43. Las rutas deben contener solo caracteres válidos (/a-z0-9-{})
    for path in yaml_dict.get("paths", {}).keys():
        if not re.match(r'^(/[a-zA-Z0-9{}\-]*)+$', path):
            errores.append(f"❌ La ruta '{path}' contiene caracteres no válidos.")

    # 44. El campo 'description' de cada respuesta debe ser explícito (no usar "OK", "Success")
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for resp_code, resp_val in operation.get("responses", {}).items():
                if resp_val.get("description", "").strip().lower() in ["ok", "success"]:
                    errores.append(
                        f"❌ La descripción de la respuesta {resp_code} en {method.upper()} {path} debe ser más descriptiva que 'OK' o 'Success'.")

    # 45. Validar que cada propiedad en definitions no tenga campos redundantes (ej. example duplicado)
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if isinstance(prop_val, dict) and list(prop_val.keys()).count("example") > 1:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene un campo 'example' duplicado.")

    # 46. Validar que cada definición tenga el campo 'type' definido
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "type" not in def_val:
            errores.append(f"❌ La definición '{def_key}' no tiene definido el campo 'type'.")

    # 47. Verificar que el campo 'required' esté bien referenciado con las propiedades existentes
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        props = def_val.get("properties", {}).keys()
        requeridos = def_val.get("required", [])
        for campo in requeridos:
            if campo not in props:
                errores.append(f"❌ El campo requerido '{campo}' no existe en la definición '{def_key}'.")

    # 48. Verificar que no haya rutas definidas como "//"
    if any(path == "//" for path in yaml_dict.get("paths", {}).keys()):
        errores.append("❌ No debe existir una ruta definida como '//'.")

    # 49. Validar que las respuestas usen referencias correctas ($ref con '#/definitions/')
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code, response in operation.get("responses", {}).items():
                schema = response.get("schema", {})
            ref = schema.get("$ref", "")
            if ref and not ref.startswith("#/definitions/"):
                errores.append(f"❌ La respuesta {code} en {method.upper()} {path} tiene un $ref inválido: {ref}")

    # 50. Validar que no se use 'null' como tipo de dato
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "null":
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene tipo 'null', lo cual no es válido.")

    # 51. Validar que todas las respuestas 4xx y 5xx tengan un schema con referencia a definición
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "401", "403", "404", "409", "500"]:
                if code in operation.get("responses", {}):
                    schema = operation["responses"][code].get("schema", {})
                    if "$ref" not in schema:
                        errores.append(
                            f"❌ La respuesta {code} en {method.upper()} {path} no tiene un $ref definido en el schema.")

    # 52. Las rutas no deben contener espacios
    for path in yaml_dict.get("paths", {}).keys():
        if " " in path:
            errores.append(f"❌ La ruta '{path}' contiene espacios, lo cual no es válido.")

    # 53. El campo 'version' no debe contener caracteres especiales
    if any(c in version for c in "!@#$%^&*()+=[]{}|;:'\",?/ \\"):
        errores.append("❌ La versión del API contiene caracteres especiales no permitidos.")

    # 54. Validar que el campo host no sea una IP pública
    if re.match(r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$', yaml_dict.get("host", "")):
        errores.append("❌ El host no debe ser una dirección IP pública, debe ser un nombre de dominio.")

    # 55. Verificar que cada operación tenga al menos una respuesta 200 o 201
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            responses = operation.get("responses", {})
            if "200" not in responses and "201" not in responses:
                errores.append(f"❌ La operación {method.upper()} en {path} no tiene respuesta 200 ni 201 definida.")

    # 56. Validar que todas las definiciones usen camelCase para sus propiedades
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key in def_val.get("properties", {}).keys():
            if "_" in prop_key:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' no usa camelCase.")

    # 57. Verificar que los esquemas tipo array tengan definidos items con esquema válido
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                items = prop_val.get("items")
            if not items or not isinstance(items, dict) or ("type" not in items and "$ref" not in items):
                errores.append(
                    f"❌ El campo 'items' en el array '{prop_key}' de la definición '{def_key}' no es válido.")

    # 58. Validar que las rutas no terminen en slash (excepto si es solo '/')
    for path in yaml_dict.get("paths", {}).keys():
        if path != "/" and path.endswith("/"):
            errores.append(f"❌ La ruta '{path}' no debe terminar en '/'.")

    # 59. Verificar que los 'description' de las propiedades no estén vacíos
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if "description" in prop_val and not prop_val["description"].strip():
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene un campo 'description' vacío.")

    # 60. Validar que todos los tags tengan una descripción
    for tag in yaml_dict.get("tags", []):
        if not tag.get("description", "").strip():
            errores.append(f"❌ El tag '{tag.get('name')}' no tiene una descripción.")

    # 61. Validar que los esquemas tipo object tengan al menos una propiedad
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "object" and not def_val.get("properties"):
            errores.append(f"❌ La definición '{def_key}' es un objeto pero no tiene propiedades definidas.")

    # 62. Validar que no existan tags duplicados
    nombres_tags = [tag.get("name") for tag in yaml_dict.get("tags", [])]
    if len(nombres_tags) != len(set(nombres_tags)):
        errores.append("❌ Existen tags duplicados en la especificación.")

    # 63. Validar que todas las operaciones usen un tag existente
    tags_definidos = set(nombres_tags)
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for tag in operation.get("tags", []):
                if tag not in tags_definidos:
                    errores.append(
                        f"❌ El tag '{tag}' usado en {method.upper()} {path} no está definido en la sección 'tags'.")

    # 64. Verificar que todos los métodos definidos tengan valores válidos para 'consumes' y 'produces'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for campo in ["consumes", "produces"]:
                if campo in operation:
                    for mime in operation[campo]:
                        if mime not in ["application/json", "application/xml", "multipart/form-data",
                                        "application/x-www-form-urlencoded"]:
                            errores.append(
                                f"❌ El campo '{campo}' en {method.upper()} {path} tiene un tipo MIME inválido: {mime}")

    # 65. Validar que los campos tipo integer tengan definido un formato ('int32' o 'int64')
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "integer" and "format" not in prop_val:
                errores.append(
                    f"❌ La propiedad '{prop_key}' en '{def_key}' es integer pero no tiene definido un formato.")

    # 66. Validar que los parámetros tipo integer tengan definido el formato
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "integer" and "format" not in param:
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} es integer pero no tiene formato definido.")

    # 67. Validar que los parámetros tipo array tengan definido el tipo de sus items
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "array":
                    items = param.get("items", {})
                    if "type" not in items and "$ref" not in items:
                        errores.append(
                            f"❌ El parámetro array '{param.get('name')}' en {method.upper()} {path} no define el tipo de 'items'.")

    # 68. Validar que las respuestas 201 tengan ejemplo de objeto creado
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if "201" in operation.get("responses", {}):
                ejemplos = operation["responses"]["201"].get("examples")
            if not ejemplos:
                errores.append(f"❌ La respuesta 201 de {method.upper()} en {path} no incluye ejemplos.")

    # 69. Validar que los ejemplos no estén vacíos
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            ejemplo = prop_val.get("example")
            if ejemplo == "" or ejemplo is None:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene un ejemplo vacío.")

    # 70. Validar que no se usen valores boolean como strings ("true"/"false")
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string" and str(prop_val.get("example", "")).lower() in ["true", "false"]:
                errores.append(
                    f"❌ La propiedad '{prop_key}' en '{def_key}' parece ser booleana pero está declarada como string.")

    # 71. Validar que los valores boolean estén definidos correctamente
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "boolean":
                ejemplo = prop_val.get("example")
            if ejemplo not in [True, False]:
                errores.append(f"❌ La propiedad booleana '{prop_key}' en '{def_key}' debe tener ejemplo True o False.")

    # 72. Validar que cada operación tenga identificador único (operationId)
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if not operation.get("operationId"):
                errores.append(f"❌ La operación {method.upper()} en {path} no tiene definido operationId.")

    # 73. Validar que los operationId no estén duplicados
    operation_ids = []
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            op_id = operation.get("operationId")
            if op_id:
                if op_id in operation_ids:
                    errores.append(f"❌ operationId duplicado: '{op_id}' en {method.upper()} {path}.")
            else:
                operation_ids.append(op_id)

    # 74. Validar que las definiciones no contengan campos adicionales fuera de properties
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for key in def_val.keys():
            if key not in ["type", "properties", "required", "description", "example", "items"]:
                errores.append(f"❌ La definición '{def_key}' contiene un campo no estándar: '{key}'.")

    # 75. Validar que los ejemplos definidos estén en formato válido según su tipo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            tipo = prop_val.get("type")
            ejemplo = prop_val.get("example")
            if tipo == "integer" and not isinstance(ejemplo, int):
                errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser un entero.")
            elif tipo == "string" and not isinstance(ejemplo, str):
                errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser una cadena.")
            elif tipo == "boolean" and not isinstance(ejemplo, bool):
                errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser booleano.")
            elif tipo == "array" and not isinstance(ejemplo, list):
                errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser una lista.")

    # 76. Validar que las definiciones de tipo array tengan correctamente definido el tipo de items
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                items = prop_val.get("items", {})
            if "type" not in items and "$ref" not in items:
                errores.append(f"❌ La definición '{def_key}' contiene array '{prop_key}' sin tipo definido en items.")

    # 77. Validar que cada método tenga un método HTTP válido en minúsculas
    metodos_validos = {"get", "post", "put", "delete", "patch", "options", "head"}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method in methods:
            if method.lower() not in metodos_validos:
                errores.append(f"❌ Método HTTP inválido: '{method}' en {path}")

    # 78. Validar que no existan definiciones huérfanas (no referenciadas)
    refs_usadas = set()
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                ref = param.get("schema", {}).get("$ref")
            if ref:
                refs_usadas.add(ref.split("/")[-1])
            for resp in operation.get("responses", {}).values():
                ref = resp.get("schema", {}).get("$ref")
            if ref:
                refs_usadas.add(ref.split("/")[-1])
            definiciones_todas = set(yaml_dict.get("definitions", {}).keys())
            huérfanas = definiciones_todas - refs_usadas
            for orphan in huérfanas:
                errores.append(f"❌ La definición '{orphan}' no es utilizada en ninguna parte del contrato.")

    # 79. Validar que cada campo 'required' no esté vacío si está presente
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "required" in def_val and not def_val["required"]:
            errores.append(f"❌ La definición '{def_key}' tiene un campo 'required' vacío.")

    # 80. Validar que todas las definiciones tipo 'object' tengan al menos una propiedad 'required'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "object" and "required" not in def_val:
            errores.append(f"❌ La definición '{def_key}' es tipo object y no tiene definido 'required'.")

    # 81. Validar que los parámetros no repitan el mismo nombre y ubicación
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            vistos = set()
            for param in operation.get("parameters", []):
                clave = (param.get("name"), param.get("in"))
            if clave in vistos:
                errores.append(
                    f"❌ Parámetro duplicado '{clave[0]}' en ubicación '{clave[1]}' en {method.upper()} {path}.")
            else:
                vistos.add(clave)

    # 82. Validar que todos los parámetros tengan definido el campo 'name'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if "name" not in param or not param["name"].strip():
                    errores.append(f"❌ Parámetro sin nombre definido en {method.upper()} {path}.")

    # 83. Validar que no haya definiciones con nombres que inicien con número
    for def_key in yaml_dict.get("definitions", {}).keys():
        if def_key and def_key[0].isdigit():
            errores.append(f"❌ La definición '{def_key}' no debe iniciar con un número.")

    # 84. Validar que las propiedades tipo 'number' tengan definido el formato ('float', 'double')
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "number" and "format" not in prop_val:
                errores.append(
                    f"❌ La propiedad '{prop_key}' en '{def_key}' es tipo number pero no tiene formato definido.")

    # 85. Validar que los tags definidos no excedan los 30 caracteres
    for tag in yaml_dict.get("tags", []):
        if len(tag.get("name", "")) > 30:
            errores.append(f"❌ El nombre del tag '{tag.get('name')}' excede los 30 caracteres.")

    # 86. Validar que todas las definiciones tengan un campo 'description' general
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "description" not in def_val:
            errores.append(f"❌ La definición '{def_key}' no tiene un campo 'description' general.")

    # 87. Validar que el campo 'description' en la definición tenga mínimo 10 caracteres
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        desc = def_val.get("description", "")
        if desc and len(desc.strip()) < 10:
            errores.append(f"❌ El campo 'description' de la definición '{def_key}' es demasiado corto.")

    # 88. Validar que todas las definiciones tengan tipo especificado
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "type" not in def_val:
            errores.append(f"❌ La definición '{def_key}' no tiene especificado un tipo ('type').")

    # 89. Validar que los parámetros tipo 'string' tengan un ejemplo definido
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "string" and "example" not in param:
                    errores.append(
                        f"❌ El parámetro string '{param.get('name')}' en {method.upper()} {path} no tiene un ejemplo definido.")

    # 90. Validar que todos los parámetros tipo boolean tengan valores de ejemplo True o False
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "boolean" and param.get("example") not in [True, False]:
                    errores.append(
                        f"❌ El parámetro boolean '{param.get('name')}' en {method.upper()} {path} debe tener ejemplo True o False.")

    # 91. Validar que no existan definiciones con nombres en mayúsculas sostenidas
    for def_key in yaml_dict.get("definitions", {}).keys():
        if def_key.isupper():
            errores.append(f"❌ La definición '{def_key}' no debe estar en mayúsculas sostenidas.")

    # 92. Validar que los campos tipo string no excedan 255 caracteres en el ejemplo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string":
                ejemplo = prop_val.get("example", "")
            if isinstance(ejemplo, str) and len(ejemplo) > 255:
                errores.append(f"❌ El ejemplo del campo '{prop_key}' en '{def_key}' excede los 255 caracteres.")

    # 93. Validar que no existan definiciones con caracteres especiales en el nombre
    for def_key in yaml_dict.get("definitions", {}).keys():
        if not re.match(r'^[a-zA-Z0-9_]+$', def_key):
            errores.append(f"❌ El nombre de la definición '{def_key}' contiene caracteres especiales no permitidos.")

    # 94. Validar que los parámetros tipo number tengan ejemplo de tipo numérico
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "number":
                    ejemplo = param.get("example")
                    if not isinstance(ejemplo, (int, float)):
                        errores.append(
                            f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} debe tener ejemplo numérico.")

    # 95. Validar que las definiciones no estén vacías (sin type ni properties)
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if not def_val.get("type") and not def_val.get("properties"):
            errores.append(f"❌ La definición '{def_key}' está vacía (sin tipo ni propiedades).")

    # 96. Validar que todos los parámetros tipo array tengan ejemplo como lista
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "array":
                    ejemplo = param.get("example")
                    if not isinstance(ejemplo, list):
                        errores.append(
                            f"❌ El parámetro array '{param.get('name')}' en {method.upper()} {path} debe tener ejemplo como lista.")

    # 97. Validar que los tags tengan nombres sin espacios
    for tag in yaml_dict.get("tags", []):
        if " " in tag.get("name", ""):
            errores.append(f"❌ El nombre del tag '{tag.get('name')}' no debe contener espacios.")

    # 98. Validar que el título no termine con punto
    if nombre.endswith("."):
        errores.append("❌ El título del API no debe terminar con punto.")

    # 99. Validar que las respuestas 401 y 403 incluyan un mensaje claro de autorización
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["401", "403"]:
                if code in operation.get("responses", {}):
                    mensaje = operation["responses"][code].get("description", "").lower()
                    if "autoriz" not in mensaje:
                        errores.append(
                            f"❌ La descripción de la respuesta {code} en {method.upper()} {path} debe indicar claramente que es un problema de autorización.")

    # 100. Validar que los parámetros definidos en path estén referenciados en la URL
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            path_params = [param.get("name") for param in operation.get("parameters", []) if param.get("in") == "path"]
            for param in path_params:
                if f"{{{param}}}" not in path:
                    errores.append(
                        f"❌ El parámetro '{param}' del path en {method.upper()} {path} no está referenciado en la URL.")

    # 101. Validar que no existan definiciones sin propiedades ni referencias
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "properties" not in def_val and "$ref" not in def_val:
            errores.append(f"❌ La definición '{def_key}' no tiene propiedades ni referencias definidas.")

    # 102. Validar que no se utilicen tipos desconocidos en las definiciones
    tipos_validos = {"string", "integer", "boolean", "object", "array", "number"}
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            tipo = prop_val.get("type")
            if tipo and tipo not in tipos_validos:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' usa un tipo desconocido: '{tipo}'.")

    # 103. Validar que el campo basePath no termine con slash
    if yaml_dict.get("basePath", "").endswith("/") and yaml_dict.get("basePath") != "/":
        errores.append("❌ El campo basePath no debe terminar con '/'.")

    # 104. Validar que el campo host no contenga espacios
    if " " in yaml_dict.get("host", ""):
        errores.append("❌ El campo host contiene espacios, lo cual no es válido.")

    # 105. Validar que todos los parámetros tipo string definan un 'maxLength'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "string" and "maxLength" not in param:
                    errores.append(
                        f"❌ El parámetro string '{param.get('name')}' en {method.upper()} {path} no define maxLength.")

    # 106. Validar que los códigos de error no estén duplicados entre respuestas
    codigos_vistos = set()
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for codigo in operation.get("responses", {}).keys():
                clave = (path, method.lower(), codigo)
            if clave in codigos_vistos:
                errores.append(f"❌ Código de respuesta duplicado {codigo} en {method.upper()} {path}.")
            else:
                codigos_vistos.add(clave)

    # 107. Validar que no se definan campos llamados 'null' o 'undefined'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key in def_val.get("properties", {}).keys():
            if prop_key in ["null", "undefined"]:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene un nombre no permitido.")

    # 108. Validar que todos los parámetros tengan tipo definido si no tienen schema
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if "schema" not in param and "type" not in param:
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} no tiene tipo ni schema definido.")

    # 109. Validar que los 'examples' en responses no sean objetos vacíos
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for response in operation.get("responses", {}).values():
                if "examples" in response and response["examples"] == {}:
                    errores.append(f"❌ Hay una respuesta en {method.upper()} {path} con un ejemplo vacío.")

    # 110. Validar que todos los métodos HTTP definidos tengan al menos una respuesta
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if not operation.get("responses"):
                errores.append(f"❌ La operación {method.upper()} en {path} no tiene ninguna respuesta definida.")

    # 111. Validar que no se usen valores vacíos en 'consumes' y 'produces'
    for campo in ["consumes", "produces"]:
        if campo in yaml_dict:
            for val in yaml_dict[campo]:
                if not val.strip():
                    errores.append(f"❌ El campo '{campo}' contiene un valor vacío.")

    # 112. Validar que los ejemplos definidos coincidan con el tipo especificado
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            tipo = prop_val.get("type")
            ejemplo = prop_val.get("example")
            if tipo and ejemplo is not None:
                if tipo == "integer" and not isinstance(ejemplo, int):
                    errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser un entero.")
                elif tipo == "string" and not isinstance(ejemplo, str):
                    errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser una cadena.")
                elif tipo == "boolean" and not isinstance(ejemplo, bool):
                    errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser booleano.")
                elif tipo == "number" and not isinstance(ejemplo, (int, float)):
                    errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' debe ser un número.")

    # 113. Validar que los tags usados no contengan símbolos especiales
    for tag in yaml_dict.get("tags", []):
        nombre = tag.get("name", "")
    if not re.match(r"^[a-zA-Z0-9-]+$", nombre):
        errores.append(f"❌ El tag '{nombre}' contiene símbolos especiales no permitidos.")

    # 114. Validar que el campo 'description' de los parámetros tenga más de 5 caracteres
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                desc = param.get("description", "")
            if desc and len(desc.strip()) < 5:
                errores.append(
                    f"❌ La descripción del parámetro '{param.get('name')}' en {method.upper()} {path} es muy corta.")

    # 115. Validar que no existan campos 'deprecated' con valor diferente a booleano
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if "deprecated" in operation and not isinstance(operation["deprecated"], bool):
                errores.append(f"❌ El campo 'deprecated' en {method.upper()} {path} debe ser booleano.")

    # 116. Validar que todos los objetos anidados tengan propiedades definidas
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "object" and "properties" not in prop_val:
                errores.append(f"❌ El objeto anidado '{prop_key}' en '{def_key}' no tiene propiedades definidas.")

    # 117. Validar que cada parámetro tenga una ubicación válida ('query', 'header', 'path', 'body', 'formData')
    ubicaciones_validas = {"query", "header", "path", "body", "formData"}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") not in ubicaciones_validas: \
                        errores.append(
                            f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} tiene ubicación inválida: '{param.get('in')}'.")

    # 118. Validar que los objetos tipo array no tengan más de 2 niveles de anidación sin referencias
    def validar_anidamiento_array(items, profundidad=1):
        if not isinstance(items, dict): return profundidad
        if items.get("type") == "array":
            return validar_anidamiento_array(items.get("items", {}), profundidad + 1)
        return profundidad

    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                niveles = validar_anidamiento_array(prop_val.get("items", {}))
                if niveles > 2:
                    errores.append(
                        f"❌ El array '{prop_key}' en '{def_key}' tiene más de 2 niveles de anidamiento sin $ref.")

    # 119. Validar que todos los campos 'enum' tengan al menos un valor
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if "enum" in prop_val and not prop_val["enum"]:
                errores.append(f"❌ El campo enum '{prop_key}' en '{def_key}' está vacío.")

    # 120. Validar que las respuestas de error tengan descripción con al menos 10 caracteres
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "401", "403", "404", "500"]:
                if code in operation.get("responses", {}):
                    desc = operation["responses"][code].get("description", "")
                    if len(desc.strip()) < 10:
                        errores.append(
                            f"❌ La descripción de la respuesta {code} en {method.upper()} {path} debe tener al menos 10 caracteres.")

    # 121. Validar que las propiedades tipo string tengan definido un mínimo y máximo de longitud
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string":
                if "minLength" not in prop_val or "maxLength" not in prop_val:
                    errores.append(
                        f"❌ La propiedad string '{prop_key}' en '{def_key}' debe definir minLength y maxLength.")

    # 122. Validar que las propiedades tipo integer tengan mínimo y máximo si son campos numéricos restringidos
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "integer":
                if "minimum" not in prop_val or "maximum" not in prop_val:
                    errores.append(f"❌ La propiedad integer '{prop_key}' en '{def_key}' debe definir mínimo y máximo.")

    # 123. Validar que los tags no se repitan dentro de una misma operación
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            tags = operation.get("tags", [])
            if len(tags) != len(set(tags)):
                errores.append(f"❌ La operación {method.upper()} en {path} contiene tags repetidos.")

    # 124. Validar que todos los esquemas de parámetros tipo object usen $ref
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "body" and "schema" in param:
                    schema = param["schema"]
                    if schema.get("type") == "object" and "$ref" not in schema:
                        errores.append(
                            f"❌ El parámetro body '{param.get('name')}' en {method.upper()} {path} es tipo object y no usa $ref.")

    # 125. Validar que todos los valores en enums sean únicos
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            enum = prop_val.get("enum", [])
            if len(enum) != len(set(enum)):
                errores.append(f"❌ El enum de la propiedad '{prop_key}' en '{def_key}' contiene valores duplicados.")

    # 126. Validar que no se usen campos innecesarios como 'id' global en definiciones
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "id" in def_val:
            errores.append(f"❌ La definición '{def_key}' contiene un campo 'id' innecesario a nivel global.")

    # 127. Validar que los objetos anidados tengan descripción en sus propiedades
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "object" and "properties" in prop_val:
                for sub_key, sub_val in prop_val["properties"].items():
                    if "description" not in sub_val:
                        errores.append(
                            f"❌ La subpropiedad '{sub_key}' en objeto anidado '{prop_key}' de '{def_key}' no tiene descripción.")

    # 128. Validar que cada método tenga un ejemplo completo por tipo de respuesta
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code, resp in operation.get("responses", {}).items():
                if "schema" in resp and "examples" not in resp:
                    errores.append(f"❌ La respuesta {code} en {method.upper()} {path} no tiene un ejemplo definido.")

    # 129. Validar que no se repitan operationId a nivel global
    all_operation_ids = set()
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            op_id = operation.get("operationId")
            if op_id:
                if op_id in all_operation_ids:
                    errores.append(f"❌ El operationId '{op_id}' está duplicado en {method.upper()} {path}.")
                else:
                    all_operation_ids.add(op_id)
    # 130. Validar que no haya paths que se diferencien solo por mayúsculas/minúsculas
    paths_list = list(yaml_dict.get("paths", {}).keys())
    lower_paths = [p.lower() for p in paths_list]
    if len(lower_paths) != len(set(lower_paths)):
        errores.append("❌ Existen rutas que se diferencian solo por mayúsculas/minúsculas.")

    # 131. Validar que todas las respuestas tengan tipo MIME válido (application/json, etc.)
    mime_validos = {"application/json", "application/xml", "text/plain", "text/html"}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for campo in ["produces"]:
                tipos = operation.get(campo, [])
                for tipo in tipos:
                    if tipo not in mime_validos:
                        errores.append(f"❌ El tipo MIME '{tipo}' en {campo} de {method.upper()} {path} no es válido.")

    # 132. Validar que todos los parámetros tipo formData tengan definido 'type'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "formData" and "type" not in param:
                    errores.append(
                        f"❌ El parámetro formData '{param.get('name')}' en {method.upper()} {path} no tiene definido el tipo.")

    # 133. Validar que cada método tenga definido 'consumes' si usa formData
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if any(p.get("in") == "formData" for p in operation.get("parameters", [])):
                if "consumes" not in operation:
                    errores.append(
                        f"❌ La operación {method.upper()} en {path} usa formData pero no tiene 'consumes' definido.")

    # 134. Validar que no existan definiciones con más de 20 propiedades (demasiado complejo)
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "properties" in def_val and len(def_val["properties"]) > 20:
            errores.append(f"❌ La definición '{def_key}' tiene más de 20 propiedades, lo cual puede ser muy complejo.")

    # 135. Validar que los tags definidos no se repitan en diferentes secciones del documento
    tag_names = [tag.get("name") for tag in yaml_dict.get("tags", [])]
    if len(tag_names) != len(set(tag_names)):
        errores.append("❌ Existen tags duplicados en la sección 'tags' del documento.")

    # 136. Validar que no existan propiedades llamadas 'password' sin restricciones de longitud mínima
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if "password" in prop_key.lower() and "minLength" not in prop_val:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' debería tener minLength si es un password.")

    # 137. Validar que todos los arrays tengan definida una longitud máxima si son listas controladas
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array" and "maxItems" not in prop_val:
                errores.append(f"❌ El array '{prop_key}' en '{def_key}' no tiene definido 'maxItems'.")

    # 138. Validar que no existan propiedades con el mismo nombre en múltiples definiciones (colisión potencial)
    nombres_propiedades = {}
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key in def_val.get("properties", {}).keys():
            if prop_key in nombres_propiedades and nombres_propiedades[prop_key] != def_key:
                errores.append(
                    f"❌ La propiedad '{prop_key}' está duplicada entre '{nombres_propiedades[prop_key]}' y '{def_key}'.")
            else:
                nombres_propiedades[prop_key] = def_key

    # 139. Validar que los parámetros en 'formData' no estén vacíos
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "formData" and not param.get("name"):
                    errores.append(f"❌ Hay un parámetro en formData sin nombre en {method.upper()} {path}.")

    # 140. Validar que todos los parámetros tengan un campo 'description' con al menos 10 caracteres
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                desc = param.get("description", "")
                if len(desc.strip()) < 10:
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} tiene una descripción muy corta.")

    # 141. Validar que no se use el mismo nombre de propiedad en distintos contextos con diferentes tipos
    propiedades_tipo = {}
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            tipo = prop_val.get("type")
            if prop_key in propiedades_tipo and propiedades_tipo[prop_key] != tipo:
                errores.append(
                    f"❌ La propiedad '{prop_key}' tiene tipos distintos en múltiples definiciones ('{propiedades_tipo[prop_key]}' y '{tipo}').")
            else:
                propiedades_tipo[prop_key] = tipo

    # 142. Validar que los códigos de error tengan ejemplos en responses
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "401", "403", "404", "500"]:
                if code in operation.get("responses", {}):
                    ejemplos = operation["responses"][code].get("examples")
                    if not ejemplos:
                        errores.append(
                            f"❌ La respuesta de error {code} en {method.upper()} {path} no tiene ejemplos definidos.")

    # 143. Validar que el campo 'host' no comience con 'http'
    if yaml_dict.get("host", "").startswith("http"):
        errores.append("❌ El campo 'host' no debe incluir 'http', solo el dominio.")

    # 144. Validar que no existan tags definidos con símbolos como @, #, $, %, etc.
    for tag in yaml_dict.get("tags", []):
        if re.search(r"[@#$%&]", tag.get("name", "")):
            errores.append(f"❌ El tag '{tag.get('name')}' contiene símbolos especiales no permitidos.")

    # 145. Validar que las definiciones con tipo object no incluyan 'items'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "object" and "items" in def_val:
            errores.append(f"❌ La definición '{def_key}' es un objeto pero contiene 'items', lo cual no es válido.")

    # 146. Validar que los campos tipo boolean no tengan ejemplo como string ("true"/"false")
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "boolean":
                ejemplo = prop_val.get("example")
                if isinstance(ejemplo, str):
                    errores.append(
                        f"❌ El ejemplo del campo boolean '{prop_key}' en '{def_key}' está definido como string.")

    # 147. Validar que cada definición tenga propiedades únicas (no repetidas por error de carga)
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        props = def_val.get("properties", {})
        if len(props) != len(set(props.keys())):
            errores.append(f"❌ La definición '{def_key}' tiene propiedades duplicadas.")

    # 148. Validar que los objetos anidados no tengan más de un nivel profundo sin $ref
    def profundidad_objeto(obj, nivel=1):
        if not isinstance(obj, dict) or "properties" not in obj:
            return nivel
        max_prof = nivel
        for v in obj["properties"].values():
            if v.get("type") == "object":
                max_prof = max(max_prof, profundidad_objeto(v, nivel + 1))
        return max_prof

    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        profundidad = profundidad_objeto(def_val)
        if profundidad > 2:
            errores.append(f"❌ La definición '{def_key}' tiene un objeto anidado con más de 1 nivel sin uso de $ref.")

    # 149. Validar que los ejemplos definidos en cada propiedad no usen valores nulos innecesarios
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("example") is None:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene un ejemplo nulo.")

    # 150. Validar que los valores de ejemplo para parámetros tipo integer no sean strings
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "integer" and isinstance(param.get("example"), str):
                    errores.append(
                        f"❌ El ejemplo del parámetro '{param.get('name')}' en {method.upper()} {path} es string pero debería ser entero.")

    # 151. Validar que los arrays anidados usen $ref en su segundo nivel
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                items = prop_val.get("items", {})
                if items.get("type") == "array":
                    subitems = items.get("items", {})
                    if "$ref" not in subitems:
                        errores.append(
                            f"❌ El array anidado '{prop_key}' en '{def_key}' no usa $ref en su segundo nivel.")

    # 152. Validar que las rutas no contengan doble slash excepto al inicio
    for path in yaml_dict.get("paths", {}).keys():
        if "//" in path[1:]:
            errores.append(f"❌ La ruta '{path}' contiene doble slash en posición inválida.")

    # 153. Validar que las definiciones no tengan propiedades llamadas igual que el nombre de la definición
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_key in def_val.get("properties", {}):
            errores.append(
                f"❌ La definición '{def_key}' tiene una propiedad con su mismo nombre, lo cual no es recomendable.")

    # 154. Validar que los tipos MIME en 'consumes' sean consistentes entre endpoints que usen formData
    mime_por_ruta = {}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if any(p.get("in") == "formData" for p in operation.get("parameters", [])):
                consumes = tuple(operation.get("consumes", []))
                if path in mime_por_ruta and mime_por_ruta[path] != consumes:
                    errores.append(
                        f"❌ Inconsistencia en tipos MIME 'consumes' para formData en {method.upper()} {path}.")
                mime_por_ruta[path] = consumes

    # 155. Validar que los parámetros con valores enumerados usen 'enum'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if "enum" not in param and isinstance(param.get("example"), str) and "|" in param.get("example", ""):
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} parece tener valores enumerados sin usar 'enum'.")

    # 156. Validar que las definiciones tipo array no tengan 'properties'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "array" and "properties" in def_val:
            errores.append(f"❌ La definición '{def_key}' es tipo array pero tiene 'properties'.")

    # 157. Validar que los tags no excedan los 3 niveles jerárquicos con guiones
    for tag in yaml_dict.get("tags", []):
        if tag.get("name", "").count("-") > 2:
            errores.append(f"❌ El tag '{tag.get('name')}' tiene más de 3 niveles jerárquicos separados por guiones.")

    # 158. Validar que no existan parámetros sin campo 'in'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if "in" not in param:
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} no tiene campo 'in' definido.")

    # 159. Validar que todos los parámetros de tipo query tengan tipo especificado
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "query" and "type" not in param:
                    errores.append(
                        f"❌ El parámetro de query '{param.get('name')}' en {method.upper()} {path} no tiene tipo definido.")
    # 160. Validar que los parámetros tipo path estén definidos como 'required: true'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "path" and not param.get("required", False):
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} debe ser obligatorio (required: true).")

    # 161. Validar que los campos 'format' usados sean válidos para el tipo declarado
    formatos_validos = {
        "integer": {"int32", "int64"},
        "number": {"float", "double"},
        "string": {"date", "date-time", "byte", "binary", "password"}
    }
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            tipo = prop_val.get("type")
            formato = prop_val.get("format")
            if tipo and formato and tipo in formatos_validos and formato not in formatos_validos[tipo]:
                errores.append(
                    f"❌ El formato '{formato}' no es válido para el tipo '{tipo}' en '{prop_key}' de '{def_key}'.")

    # 162. Validar que los parámetros definidos en el path no usen tipo 'object'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "path" and param.get("type") == "object":
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} no puede ser tipo 'object'.")

    # 163. Validar que los ejemplos definidos en responses coincidan con el tipo MIME
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for resp in operation.get("responses", {}).values():
                if "examples" in resp:
                    for mime, ejemplo in resp["examples"].items():
                        if mime not in ["application/json", "application/xml", "text/plain"]:
                            errores.append(f"❌ El tipo MIME '{mime}' en examples no es válido.")

    # 164. Validar que no se use 'description' vacío en definiciones de respuesta
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        desc = def_val.get("description", "")
        if desc == "":
            errores.append(f"❌ La definición '{def_key}' tiene un campo 'description' vacío.")

    # 165. Validar que el campo schemes tenga solo 'https'
    schemes = yaml_dict.get("schemes", [])
    if schemes and any(s.lower() != "https" for s in schemes):
        errores.append("❌ El campo 'schemes' debe contener solo 'https'.")

    # 166. Validar que el basePath comience con '/'
    basePath = yaml_dict.get("basePath", "")
    if basePath and not basePath.startswith("/"):
        errores.append("❌ El campo 'basePath' debe comenzar con '/'.")

    # 167. Validar que las rutas no usen caracteres especiales como ?,=,& en la definición
    for path in yaml_dict.get("paths", {}).keys():
        if any(c in path for c in "?=&"):
            errores.append(f"❌ La ruta '{path}' contiene caracteres especiales no permitidos.")

    # 168. Validar que todos los parámetros definidos como boolean tengan ejemplo definido como True o False
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "boolean" and param.get("example") not in [True, False]:
                    errores.append(
                        f"❌ El parámetro boolean '{param.get('name')}' en {method.upper()} {path} no tiene un ejemplo válido.")

    # 169. Validar que no existan definiciones sin descripción, propiedades ni ejemplo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if not def_val.get("description") and not def_val.get("properties") and not def_val.get("example"):
            errores.append(f"❌ La definición '{def_key}' está vacía (sin descripción, propiedades ni ejemplo).")

    # 170. Validar que las definiciones tipo object tengan al menos una propiedad o $ref
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "object" and not def_val.get("properties") and "$ref" not in def_val:
            errores.append(f"❌ La definición '{def_key}' es tipo object pero no tiene propiedades ni $ref.")

    # 171. Validar que los parámetros en body usen esquema con $ref
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "body":
                    schema = param.get("schema", {})
                    if "type" in schema and schema["type"] == "object" and "$ref" not in schema:
                        errores.append(
                            f"❌ El parámetro body '{param.get('name')}' en {method.upper()} {path} no usa un esquema con $ref.")

    # 172. Validar que las propiedades tipo array tengan definido minItems y maxItems
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                if "minItems" not in prop_val or "maxItems" not in prop_val:
                    errores.append(f"❌ El array '{prop_key}' en '{def_key}' no tiene definidos minItems y maxItems.")

    # 173. Validar que las definiciones tipo enum no usen descripciones vacías
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if "enum" in prop_val and "description" in prop_val and not prop_val["description"].strip():
                errores.append(f"❌ El enum '{prop_key}' en '{def_key}' tiene una descripción vacía.")

    # 174. Validar que los parámetros tipo header tengan tipo definido
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "header" and "type" not in param:
                    errores.append(
                        f"❌ El parámetro de header '{param.get('name')}' en {method.upper()} {path} no tiene tipo definido.")

    # 175. Validar que no existan propiedades tipo array con 'type' anidado igual a 'object' sin $ref
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                items = prop_val.get("items", {})
                if items.get("type") == "object" and "$ref" not in items:
                    errores.append(f"❌ El array '{prop_key}' en '{def_key}' tiene objetos anidados sin uso de $ref.")

    # 176. Validar que todos los parámetros tipo path estén incluidos en la ruta
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            path_params = [p.get("name") for p in operation.get("parameters", []) if p.get("in") == "path"]
            for param in path_params:
                if f"{{{param}}}" not in path:
                    errores.append(f"❌ El parámetro de path '{param}' no está incluido en la ruta {path}.")

    # 177. Validar que las propiedades tipo boolean no usen valores 0/1 como ejemplo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "boolean" and prop_val.get("example") in [0, 1]:
                errores.append(
                    f"❌ El campo boolean '{prop_key}' en '{def_key}' usa 0/1 como ejemplo en lugar de True/False.")

    # 178. Validar que todos los tags tengan campo 'name'
    for tag in yaml_dict.get("tags", []):
        if "name" not in tag or not tag["name"].strip():
            errores.append("❌ Un tag definido no tiene el campo 'name'.")

    # 179. Validar que las definiciones no usen propiedades llamadas 'type' si ya está definido el tipo principal
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "type" in def_val and def_val.get("type") == "object":
            if "type" in def_val.get("properties", {}):
                errores.append(
                    f"❌ La definición '{def_key}' contiene una propiedad llamada 'type', lo cual puede causar ambigüedad.")
    # 180. Validar que los valores de enum sean consistentes en tipo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            enum_vals = prop_val.get("enum", [])
            if enum_vals and len(set(type(v) for v in enum_vals)) > 1:
                errores.append(f"❌ El enum '{prop_key}' en '{def_key}' contiene valores de distintos tipos.")

    # 181. Validar que no existan tags vacíos
    for tag in yaml_dict.get("tags", []):
        if not tag.get("name", "").strip():
            errores.append("❌ Se ha definido un tag vacío sin nombre.")

    # 182. Validar que las respuestas tipo 2xx tengan un schema definido
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code, response in operation.get("responses", {}).items():
                if code.startswith("2") and "schema" not in response:
                    errores.append(f"❌ La respuesta {code} en {method.upper()} {path} no tiene un esquema definido.")

    # 183. Validar que las respuestas tipo error incluyan código y mensaje en el ejemplo
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "401", "403", "404", "500"]:
                ejemplo = operation.get("responses", {}).get(code, {}).get("examples", {}).get("application/json", {})
                if ejemplo:
                    if "codigo" not in ejemplo or "mensaje" not in ejemplo:
                        errores.append(
                            f"❌ El ejemplo de error {code} en {method.upper()} {path} debe incluir campos 'codigo' y 'mensaje'.")

    # 184. Validar que los parámetros tipo formData no usen tipo 'object'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "formData" and param.get("type") == "object":
                    errores.append(
                        f"❌ El parámetro formData '{param.get('name')}' en {method.upper()} {path} no puede ser tipo object.")

    # 185. Validar que el campo 'produces' esté presente si hay responses con schema
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if any("schema" in resp for resp in
                   operation.get("responses", {}).values()) and "produces" not in operation:
                errores.append(
                    f"❌ La operación {method.upper()} en {path} tiene respuestas con esquema pero no define 'produces'.")

    # 186. Validar que el título de la API no contenga números si no es versión
    if re.search(r"[a-zA-Z]+\d{2,}", yaml_dict.get("info", {}).get("title", "")):
        errores.append("❌ El título del yaml_dict contiene números que no parecen parte de una versión.")

    # 187. Validar que los parámetros de tipo string no usen 'pattern' con expresiones vacías
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "string" and "pattern" in param and not param["pattern"].strip():
                    errores.append(
                        f"❌ El parámetro string '{param.get('name')}' en {method.upper()} {path} tiene un patrón vacío.")

    # 188. Validar que los tags utilizados en operaciones estén definidos globalmente
    tags_definidos = {tag.get("name") for tag in yaml_dict.get("tags", [])}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for tag in operation.get("tags", []):
                if tag not in tags_definidos:
                    errores.append(
                        f"❌ El tag '{tag}' en {method.upper()} {path} no está definido en la sección global de tags.")

    # 189. Validar que los métodos definidos en paths no estén vacíos (sin contenido)
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if not operation:
                errores.append(f"❌ La operación {method.upper()} en {path} está definida pero vacía.")

    # 190. Validar que los esquemas referenciados con $ref existan en 'definitions'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for resp in operation.get("responses", {}).values():
                if "schema" in resp and "$ref" in resp["schema"]:
                    ref = resp["schema"]["$ref"].split("/")[-1]
                    if ref not in yaml_dict.get("definitions", {}):
                        errores.append(
                            f"❌ El esquema referenciado '{ref}' en una respuesta de {method.upper()} no está definido.")

    # 191. Validar que los parámetros con 'collectionFormat' sean tipo array
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if "collectionFormat" in param and param.get("type") != "array":
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} usa 'collectionFormat' pero no es tipo array.")

    # 192. Validar que las propiedades tipo date o date-time usen el formato correcto
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string":
                if prop_val.get("format") in ["date", "date-time"]:
                    ejemplo = prop_val.get("example", "")
                    if prop_val["format"] == "date" and not re.match(r"^\d{4}-\d{2}-\d{2}$", ejemplo):
                        errores.append(
                            f"❌ El ejemplo de fecha en '{prop_key}' de '{def_key}' no tiene formato 'YYYY-MM-DD'.")
                    elif prop_val["format"] == "date-time" and not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}",
                                                                            ejemplo):
                        errores.append(
                            f"❌ El ejemplo de fecha-hora en '{prop_key}' de '{def_key}' no tiene formato 'YYYY-MM-DDTHH:MM:SS'.")

    # 193. Validar que los códigos de error personalizados incluyan un campo 'info' con URL
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code, resp in operation.get("responses", {}).items():
                if code.startswith("4") or code.startswith("5"):
                    ejemplo = resp.get("examples", {}).get("application/json", {})
                    if ejemplo and "info" not in ejemplo:
                        errores.append(
                            f"❌ La respuesta {code} en {method.upper()} {path} no incluye campo 'info' con URL de ayuda.")

    # 194. Validar que las respuestas tipo 2xx no tengan código mayor a 299
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in operation.get("responses", {}).keys():
                if code.startswith("2") and int(code) > 299:
                    errores.append(
                        f"❌ La respuesta {code} en {method.upper()} {path} está fuera del rango válido 2xx (200–299).")

    # 195. Validar que los campos de autenticación usen securityDefinitions
    if "security" in yaml_dict:
        for item in yaml_dict["security"]:
            for key in item.keys():
                if key not in yaml_dict.get("securityDefinitions", {}):
                    errores.append(
                        f"❌ La seguridad '{key}' está referenciada pero no está definida en 'securityDefinitions'.")

    # 196. Validar que las definiciones no usen propiedades reservadas como 'default' incorrectamente
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if "default" in prop_val and not isinstance(prop_val["default"], (str, int, float, bool, list, dict)):
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene un valor 'default' inválido.")

    # 197. Validar que las respuestas de error incluyan campo 'detalles' si aplica
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "500"]:
                ejemplo = operation.get("responses", {}).get(code, {}).get("examples", {}).get("application/json", {})
                if ejemplo and "detalles" not in ejemplo:
                    errores.append(f"❌ La respuesta {code} en {method.upper()} {path} no incluye campo 'detalles'.")

    # 198. Validar que los tags estén en minúsculas y separados por guiones
    for tag in yaml_dict.get("tags", []):
        nombre = tag.get("name", "")
        if nombre != nombre.lower() or " " in nombre or "_" in nombre:
            errores.append(f"❌ El nombre del tag '{nombre}' debe estar en minúsculas y separado por guiones.")

    # 199. Validar que todos los parámetros tengan una clave 'required' explícita si aplica
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") != "body" and "required" not in param:
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} debe declarar explícitamente si es requerido.")

    # 200. Validar que las rutas no terminen en slash innecesario (excepto '/')
    for path in yaml_dict.get("paths", {}).keys():
        if path != "/" and path.endswith("/"):
            errores.append(f"❌ La ruta '{path}' termina en slash innecesario.")

    # 201. Validar que los parámetros no tengan nombre duplicado dentro del mismo método
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            nombres = [param.get("name") for param in operation.get("parameters", [])]
            if len(nombres) != len(set(nombres)):
                errores.append(f"❌ Hay parámetros con nombres duplicados en {method.upper()} {path}.")

    # 202. Validar que los códigos de respuesta estén dentro del rango válido (100–599)
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in operation.get("responses", {}).keys():
                if not code.isdigit() or not (100 <= int(code) <= 599):
                    errores.append(
                        f"❌ El código de respuesta '{code}' en {method.upper()} {path} está fuera del rango 100–599.")

    # 203. Validar que los objetos anidados con más de un nivel usen $ref en lugar de inline
    def revisar_objetos_anidados(obj, nivel=1):
        if not isinstance(obj, dict): return
        for k, v in obj.get("properties", {}).items():
            if v.get("type") == "object":
                if nivel >= 2 and "$ref" not in v:
                    errores.append(f"❌ El objeto anidado '{k}' tiene más de 1 nivel sin usar $ref.")
                revisar_objetos_anidados(v, nivel + 1)

    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        revisar_objetos_anidados(def_val)

    # 204. Validar que los ejemplos definidos no usen campos no declarados en properties
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        properties = def_val.get("properties", {})
        example = def_val.get("example", {})
        if isinstance(example, dict):
            for k in example:
                if k not in properties:
                    errores.append(
                        f"❌ El ejemplo de '{def_key}' contiene campo '{k}' que no está definido en properties.")

    # 205. Validar que las definiciones tipo object no usen type: array
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "array" and "properties" in def_val:
            errores.append(f"❌ La definición '{def_key}' no puede ser array y tener propiedades a la vez.")

    # 206. Validar que cada método tenga un summary y description definidos
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if not operation.get("summary") or not operation.get("description"):
                errores.append(
                    f"❌ La operación {method.upper()} en {path} no tiene 'summary' y 'description' definidos.")

    # 207. Validar que las rutas no se repitan en métodos diferentes sin razón
    rutas = {}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method in methods:
            key = (path.lower(), method.lower())
            if key in rutas:
                errores.append(f"❌ La combinación {method.upper()} {path} está duplicada.")
            rutas[key] = True

    # 208. Validar que los parámetros tipo array tengan definido 'items'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "array" and "items" not in param:
                    errores.append(
                        f"❌ El parámetro array '{param.get('name')}' en {method.upper()} {path} no tiene definido 'items'.")

    # 209. Validar que las respuestas tipo 200 tengan campo 'example' en responses
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            resp = operation.get("responses", {}).get("200", {})
            if "examples" not in resp:
                errores.append(f"❌ La respuesta 200 en {method.upper()} {path} no tiene definido un ejemplo.")

    # 210. Validar que los ejemplos en respuestas de error contengan 'folio'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for code in ["400", "500"]:
                ejemplo = operation.get("responses", {}).get(code, {}).get("examples", {}).get("application/json", {})
                if ejemplo and "folio" not in ejemplo:
                    errores.append(
                        f"❌ La respuesta {code} en {method.upper()} {path} no incluye el campo 'folio' en su ejemplo.")

    # 211. Validar que los campos tipo string con formato 'date' no tengan ejemplo vacío
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string" and prop_val.get("format") == "date" and not prop_val.get("example"):
                errores.append(
                    f"❌ La propiedad '{prop_key}' en '{def_key}' es tipo date pero no tiene ejemplo definido.")

    # 212. Validar que cada definición tenga un nombre único y no se repita
    nombres_definiciones = set()
    for def_key in yaml_dict.get("definitions", {}).keys():
        if def_key in nombres_definiciones:
            errores.append(f"❌ La definición '{def_key}' está duplicada.")
        else:
            nombres_definiciones.add(def_key)

    # 213. Validar que todos los objetos en 'example' sean válidos JSON (no strings JSON)
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        ejemplo = def_val.get("example", {})
        if isinstance(ejemplo, str):
            errores.append(f"❌ El ejemplo en '{def_key}' está como string, debe ser un objeto JSON válido.")

    # 214. Validar que las propiedades tipo string con enum usen valores string
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string" and "enum" in prop_val:
                if any(not isinstance(v, str) for v in prop_val["enum"]):
                    errores.append(f"❌ El enum de '{prop_key}' en '{def_key}' contiene valores no string.")

    # 215. Validar que no se usen propiedades llamadas 'error' dentro de objetos
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "error" in def_val.get("properties", {}):
            errores.append(
                f"❌ La definición '{def_key}' contiene una propiedad llamada 'error', lo cual puede ser ambiguo.")

    # 216. Validar que los valores por default coincidan con el tipo declarado
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            default = prop_val.get("default")
            tipo = prop_val.get("type")
            if default is not None:
                if tipo == "string" and not isinstance(default, str):
                    errores.append(f"❌ El default de '{prop_key}' en '{def_key}' no es string.")
                elif tipo == "integer" and not isinstance(default, int):
                    errores.append(f"❌ El default de '{prop_key}' en '{def_key}' no es integer.")
                elif tipo == "boolean" and not isinstance(default, bool):
                    errores.append(f"❌ El default de '{prop_key}' en '{def_key}' no es boolean.")

    # 217. Validar que los campos 'summary' no sean idénticos entre operaciones diferentes
    resumenes = set()
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            resumen = operation.get("summary", "")
            if resumen in resumenes:
                errores.append(f"❌ El summary '{resumen}' está repetido en otra operación.")
            else:
                resumenes.add(resumen)

    # 218. Validar que los parámetros tipo path no tengan default
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "path" and "default" in param:
                    errores.append(
                        f"❌ El parámetro de path '{param.get('name')}' en {method.upper()} {path} no debe tener default.")

    # 219. Validar que los campos 'description' de definiciones sean de al menos 10 caracteres
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        desc = def_val.get("description", "")
        if desc and len(desc.strip()) < 10:
            errores.append(f"❌ La definición '{def_key}' tiene una descripción demasiado corta.")
    # 220. Validar que las definiciones no contengan campos llamados 'null'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "null" in def_val.get("properties", {}):
            errores.append(f"❌ La definición '{def_key}' contiene un campo llamado 'null', lo cual no es válido.")

    # 221. Validar que los objetos con múltiples propiedades tengan al menos un ejemplo parcial
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        props = def_val.get("properties", {})
        ejemplo = def_val.get("example", {})
        if isinstance(ejemplo, dict) and props:
            if not any(k in ejemplo for k in props.keys()):
                errores.append(f"❌ El ejemplo de '{def_key}' no incluye ninguna propiedad declarada.")

    # 222. Validar que no se utilicen campos '$schema' en definiciones
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "$schema" in def_val:
            errores.append(
                f"❌ La definición '{def_key}' contiene un campo '$schema', lo cual no es parte del estándar Openyaml_dict.")

    # 223. Validar que los arrays de tipo string tengan definido un patrón si es una lista de códigos
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                items = prop_val.get("items", {})
                if items.get("type") == "string" and "pattern" not in items:
                    errores.append(
                        f"❌ El array '{prop_key}' en '{def_key}' es de strings y debería tener un patrón definido.")

    # 224. Validar que el campo 'host' no incluya puertos diferentes al 80 o 443
    host = yaml_dict.get("host", "")
    if ":" in host:
        puerto = host.split(":")[-1]
        if puerto not in ["80", "443"]:
            errores.append(f"❌ El host incluye el puerto '{puerto}', que no es estándar (80 o 443).")

    # 225. Validar que los parámetros de query tipo boolean tengan valores permitidos (true/false)
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "query" and param.get("type") == "boolean":
                    if "enum" in param and set(param["enum"]) != {True, False}:
                        errores.append(
                            f"❌ El parámetro boolean '{param.get('name')}' en {method.upper()} {path} debe tener enum con true/false.")

    # 226. Validar que los arrays definidos tengan tipo consistente en todos sus elementos de ejemplo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if isinstance(prop_val.get("example"), list) and len(prop_val["example"]) > 1:
                tipos = set(type(v) for v in prop_val["example"])
                if len(tipos) > 1:
                    errores.append(
                        f"❌ El ejemplo del array '{prop_key}' en '{def_key}' contiene elementos de tipos mixtos.")

    # 227. Validar que los parámetros tipo header no incluyan caracteres especiales en el nombre
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "header" and not re.match(r"^[A-Za-z0-9-]+$", param.get("name", "")):
                    errores.append(
                        f"❌ El parámetro de header '{param.get('name')}' en {method.upper()} {path} contiene caracteres inválidos.")

    # 228. Validar que el campo 'info.version' tenga un formato semántico (X.Y.Z)
    version = yaml_dict.get("info", {}).get("version", "")
    if version and not re.match(r"^\d+\.\d+\.\d+$", version):
        errores.append("❌ El campo 'info.version' no tiene un formato semántico válido (X.Y.Z).")

    # 229. Validar que las respuestas tipo 201 incluyan un esquema de entidad creada
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            resp = operation.get("responses", {}).get("201", {})
            if "schema" not in resp:
                errores.append(
                    f"❌ La respuesta 201 en {method.upper()} {path} no incluye un esquema de la entidad creada.")
    # 230. Validar que los métodos HEAD no tengan cuerpo de respuesta
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if method.lower() == "head":
                for resp in operation.get("responses", {}).values():
                    if "schema" in resp:
                        errores.append(f"❌ La operación HEAD en {path} no debe tener cuerpo de respuesta definido.")

    # 231. Validar que los métodos DELETE no devuelvan códigos 201
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if method.lower() == "delete" and "201" in operation.get("responses", {}):
                errores.append(f"❌ La operación DELETE en {path} no debe devolver código 201.")

    # 232. Validar que los tags no usen nombres duplicados con diferencias de mayúsculas
    nombres_tags = set()
    for tag in yaml_dict.get("tags", []):
        nombre = tag.get("name", "")
        if nombre.lower() in nombres_tags:
            errores.append(f"❌ El tag '{nombre}' está duplicado con diferente uso de mayúsculas.")
        else:
            nombres_tags.add(nombre.lower())

    # 233. Validar que cada definición incluya un ejemplo completo si tiene más de 3 propiedades
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        props = def_val.get("properties", {})
        ejemplo = def_val.get("example", {})
        if len(props) > 3 and isinstance(ejemplo, dict):
            if not all(k in ejemplo for k in props.keys()):
                errores.append(
                    f"❌ La definición '{def_key}' tiene más de 3 propiedades pero su ejemplo no las cubre todas.")

    # 234. Validar que las rutas no incluyan verbo en el path
    for path in yaml_dict.get("paths", {}).keys():
        if re.search(r"/(get|put|post|delete|update|create|read)[^a-z]*", path, re.IGNORECASE):
            errores.append(f"❌ La ruta '{path}' contiene un verbo de operación en el path.")

    # 235. Validar que todos los parámetros tipo 'string' con 'maxLength' también definan 'minLength'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string" and "maxLength" in prop_val and "minLength" not in prop_val:
                errores.append(f"❌ La propiedad string '{prop_key}' en '{def_key}' tiene maxLength pero no minLength.")

    # 236. Validar que no existan definiciones tipo boolean con default = null
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "boolean" and prop_val.get("default") is None:
                errores.append(f"❌ La propiedad boolean '{prop_key}' en '{def_key}' tiene default nulo.")

    # 237. Validar que los headers definidos no utilicen nombres estándar incorrectos
    headers_reservados = {"Content-Type", "Authorization", "Accept", "User-Agent"}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "header" and param.get("name") in headers_reservados:
                    errores.append(
                        f"❌ El parámetro header '{param.get('name')}' en {method.upper()} {path} es un header estándar y no debe redefinirse.")

    # 238. Validar que las respuestas 204 no tengan schema definido
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if "204" in operation.get("responses", {}):
                resp = operation["responses"]["204"]
                if "schema" in resp:
                    errores.append(f"❌ La respuesta 204 en {method.upper()} {path} no debe tener un esquema definido.")

    # 239. Validar que los valores de tipo integer no usen 'example' en formato string
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "integer" and isinstance(prop_val.get("example"), str):
                errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' es string pero debe ser integer.")
    # 240. Validar que los parámetros tipo string con valores numéricos no usen ejemplo en número
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("type") == "string" and isinstance(param.get("example"), (int, float)):
                    errores.append(
                        f"❌ El ejemplo del parámetro string '{param.get('name')}' en {method.upper()} {path} es numérico.")

    # 241. Validar que los campos 'operationId' no se repitan
    operation_ids = set()
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            op_id = operation.get("operationId")
            if op_id:
                if op_id in operation_ids:
                    errores.append(f"❌ El operationId '{op_id}' en {method.upper()} {path} está duplicado.")
                else:
                    operation_ids.add(op_id)

    # 242. Validar que los parámetros tipo query que usan enum tengan definido default dentro del enum
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "query" and "enum" in param and "default" in param:
                    if param["default"] not in param["enum"]:
                        errores.append(
                            f"❌ El default de '{param.get('name')}' en {method.upper()} {path} no está en el enum.")

    # 243. Validar que las propiedades tipo number no tengan ejemplos como strings
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "number" and isinstance(prop_val.get("example"), str):
                errores.append(f"❌ El ejemplo de '{prop_key}' en '{def_key}' es string pero debe ser numérico.")

    # 244. Validar que las respuestas tipo 400 tengan un esquema común definido
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            resp = operation.get("responses", {}).get("400", {})
            if "schema" not in resp:
                errores.append(f"❌ La respuesta 400 en {method.upper()} {path} no tiene esquema definido.")

    # 245. Validar que las definiciones no incluyan propiedades con nombre en blanco
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key in def_val.get("properties", {}).keys():
            if not prop_key.strip():
                errores.append(f"❌ La definición '{def_key}' contiene una propiedad sin nombre válido.")

    # 246. Validar que los parámetros tipo header tengan definido el campo 'required'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "header" and "required" not in param:
                    errores.append(
                        f"❌ El parámetro header '{param.get('name')}' en {method.upper()} {path} no declara si es requerido.")

    # 247. Validar que las definiciones tipo array no tengan más de 2 niveles anidados
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "array":
            items = def_val.get("items", {})
            if items.get("type") == "array":
                subitems = items.get("items", {})
                if subitems.get("type") == "array":
                    errores.append(f"❌ La definición '{def_key}' tiene arrays con más de dos niveles anidados.")

    # 248. Validar que los campos string que representen códigos tengan patrón alfanumérico
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if "codigo" in prop_key.lower() and prop_val.get("type") == "string" and "pattern" not in prop_val:
                errores.append(
                    f"❌ La propiedad '{prop_key}' en '{def_key}' representa un código y debería tener un patrón alfanumérico.")

    # 249. Validar que los parámetros de tipo path no usen enum
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "path" and "enum" in param:
                    errores.append(
                        f"❌ El parámetro de path '{param.get('name')}' en {method.upper()} {path} no debe usar enum.")

    # 250. Validar que no existan definiciones sin ningún campo 'properties'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "object" and not def_val.get("properties"):
            errores.append(f"❌ La definición '{def_key}' es tipo object pero no tiene ninguna propiedad definida.")

    # 251. Validar que los ejemplos de respuesta de tipo 200 usen el mismo tipo que el esquema
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            resp = operation.get("responses", {}).get("200", {})
            schema = resp.get("schema", {})
            ejemplo = resp.get("examples", {}).get("application/json")
            if schema and ejemplo:
                if "$ref" in schema:
                    ref = schema["$ref"].split("/")[-1]
                    tipo_def = yaml_dict.get("definitions", {}).get(ref, {}).get("type")
                    if tipo_def == "object" and not isinstance(ejemplo, dict):
                        errores.append(f"❌ El ejemplo de respuesta 200 en {method.upper()} {path} debe ser un objeto.")
                    if tipo_def == "array" and not isinstance(ejemplo, list):
                        errores.append(f"❌ El ejemplo de respuesta 200 en {method.upper()} {path} debe ser una lista.")

    # 252. Validar que no existan definiciones con propiedad 'null'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if "null" in def_val:
            errores.append(f"❌ La definición '{def_key}' contiene una propiedad 'null', lo cual no es válido.")

    # 253. Validar que todos los parámetros tengan un campo 'description'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if "description" not in param or not param["description"].strip():
                    errores.append(
                        f"❌ El parámetro '{param.get('name')}' en {method.upper()} {path} no tiene descripción.")

    # 254. Validar que los parámetros tipo query de tipo string no usen números como ejemplo
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "query" and param.get("type") == "string" and isinstance(param.get("example"),
                                                                                               (int, float)):
                    errores.append(
                        f"❌ El ejemplo del parámetro string '{param.get('name')}' en {method.upper()} {path} no debe ser numérico.")

    # 255. Validar que todos los tags usados estén definidos en la sección global
    tags_definidos = {tag.get("name") for tag in yaml_dict.get("tags", [])}
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for tag in operation.get("tags", []):
                if tag not in tags_definidos:
                    errores.append(f"❌ El tag '{tag}' en {method.upper()} {path} no está definido globalmente.")

    # 256. Validar que cada definición tenga al menos una propiedad con ejemplo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        props = def_val.get("properties", {})
        if props and all("example" not in p for p in props.values()):
            errores.append(f"❌ La definición '{def_key}' no tiene ejemplos definidos en sus propiedades.")

    # 257. Validar que las respuestas tipo 500 tengan descripción detallada
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            resp = operation.get("responses", {}).get("500", {})
            if "description" not in resp or len(resp["description"].strip()) < 10:
                errores.append(
                    f"❌ La respuesta 500 en {method.upper()} {path} tiene una descripción muy corta o vacía.")

    # 258. Validar que los nombres de las propiedades no usen caracteres especiales
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key in def_val.get("properties", {}).keys():
            if not re.match(r"^[a-zA-Z0-9_]+$", prop_key):
                errores.append(
                    f"❌ El nombre de la propiedad '{prop_key}' en '{def_key}' contiene caracteres especiales.")

    # 259. Validar que el campo 'info.title' tenga al menos 5 caracteres
    titulo = yaml_dict.get("info", {}).get("title", "")
    if titulo and len(titulo.strip()) < 5:
        errores.append("❌ El campo 'info.title' tiene menos de 5 caracteres.")

    # 260. Validar que los tags globales tengan una descripción
    for tag in yaml_dict.get("tags", []):
        if "description" not in tag or not tag["description"].strip():
            errores.append(f"❌ El tag global '{tag.get('name')}' no tiene descripción.")

    # 261. Validar que los parámetros tipo query definidos como boolean tengan valores válidos (true/false)
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "query" and param.get("type") == "boolean":
                    ejemplo = param.get("example")
                    if ejemplo not in [True, False]:
                        errores.append(
                            f"❌ El ejemplo del parámetro boolean '{param.get('name')}' en {method.upper()} {path} no es válido.")

    # 262. Validar que los títulos de las APIs no excedan los 80 caracteres
    titulo = yaml_dict.get("info", {}).get("title", "")
    if len(titulo) > 80:
        errores.append("❌ El título del API excede los 80 caracteres permitidos.")

    # 263. Validar que los nombres de parámetros en headers estén en formato 'X-Nombre-Cabecera'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "header" and not param.get("name", "").startswith("X-"):
                    errores.append(f"❌ El header '{param.get('name')}' en {method.upper()} {path} no empieza con 'X-'.")

    # 264. Validar que los esquemas de respuesta no usen tipos mixtos (e.g. type: [string, null])
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        tipo = def_val.get("type")
        if isinstance(tipo, list):
            errores.append(f"❌ La definición '{def_key}' usa tipo mixto, lo cual no está permitido.")

    # 265. Validar que los campos 'description' en parámetros no usen lenguaje técnico excesivo
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                desc = param.get("description", "")
                if any(palabra in desc.lower() for palabra in ["dto", "json", "payload", "estructura"]):
                    errores.append(
                        f"❌ La descripción del parámetro '{param.get('name')}' en {method.upper()} {path} usa lenguaje técnico innecesario.")

    # 266. Validar que el basePath no tenga doble slash excepto al inicio
    basePath = yaml_dict.get("basePath", "")
    if "//" in basePath[1:]:
        errores.append("❌ El campo 'basePath' contiene doble slash innecesario.")

    # 267. Validar que las respuestas tipo 401 incluyan descripción y esquema
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            resp = operation.get("responses", {}).get("401", {})
            if "description" not in resp or "schema" not in resp:
                errores.append(f"❌ La respuesta 401 en {method.upper()} {path} no tiene descripción o esquema.")

    # 268. Validar que todos los parámetros tipo query tengan un campo 'name' válido
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "query" and not param.get("name"):
                    errores.append(f"❌ Un parámetro de query en {method.upper()} {path} no tiene nombre definido.")

    # 269. Validar que los tags no contengan espacios en blanco
    for tag in yaml_dict.get("tags", []):
        if " " in tag.get("name", ""):
            errores.append(f"❌ El tag '{tag.get('name')}' contiene espacios en blanco, lo cual no es permitido.")
    # 270. Validar que los ejemplos en campos tipo 'array' tengan al menos un elemento
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "array":
                ejemplo = prop_val.get("example", [])
                if isinstance(ejemplo, list) and not ejemplo:
                    errores.append(f"❌ El ejemplo del array '{prop_key}' en '{def_key}' está vacío.")

    # 271. Validar que las definiciones de tipo array tengan un campo 'items' definido con tipo
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        if def_val.get("type") == "array":
            items = def_val.get("items", {})
            if "type" not in items and "$ref" not in items:
                errores.append(f"❌ La definición '{def_key}' es un array pero su campo 'items' no tiene tipo ni $ref.")

    # 272. Validar que los nombres de parámetros no estén en mayúsculas
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                nombre = param.get("name", "")
                if any(c.isupper() for c in nombre):
                    errores.append(f"❌ El parámetro '{nombre}' en {method.upper()} {path} contiene mayúsculas.")

    # 273. Validar que los parámetros tipo query con formato 'date' tengan ejemplos válidos
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "query" and param.get("format") == "date":
                    ejemplo = param.get("example", "")
                    if not re.match(r"^\d{4}-\d{2}-\d{2}$", ejemplo):
                        errores.append(
                            f"❌ El ejemplo del parámetro '{param.get('name')}' debe tener formato 'YYYY-MM-DD'.")

    # 274. Validar que los valores default en enums estén contenidos en el enum
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if "enum" in prop_val and "default" in prop_val:
                if prop_val["default"] not in prop_val["enum"]:
                    errores.append(f"❌ El valor default de '{prop_key}' en '{def_key}' no está dentro del enum.")

    # 275. Validar que las rutas no incluyan caracteres en mayúsculas
    for path in yaml_dict.get("paths", {}).keys():
        if any(c.isupper() for c in path):
            errores.append(f"❌ La ruta '{path}' contiene caracteres en mayúsculas.")

    # 276. Validar que las propiedades tipo string con enum definan también un campo 'example'
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "string" and "enum" in prop_val and "example" not in prop_val:
                errores.append(f"❌ La propiedad '{prop_key}' en '{def_key}' tiene enum pero no tiene ejemplo definido.")

    # 277. Validar que todos los métodos definidos tengan un tag asociado
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            if not operation.get("tags"):
                errores.append(f"❌ La operación {method.upper()} en {path} no tiene tags asociados.")

    # 278. Validar que los esquemas con propiedades anidadas usen $ref si el objeto tiene más de 2 propiedades
    for def_key, def_val in yaml_dict.get("definitions", {}).items():
        for prop_key, prop_val in def_val.get("properties", {}).items():
            if prop_val.get("type") == "object":
                subprops = prop_val.get("properties", {})
                if len(subprops) > 2 and "$ref" not in prop_val:
                    errores.append(f"❌ El objeto anidado '{prop_key}' en '{def_key}' debería usar $ref.")

    # 279. Validar que los parámetros definidos en body no tengan 'type' directamente sino dentro de 'schema'
    for path, methods in yaml_dict.get("paths", {}).items():
        for method, operation in methods.items():
            for param in operation.get("parameters", []):
                if param.get("in") == "body" and "type" in param:
                    errores.append(
                        f"❌ El parámetro de body '{param.get('name')}' en {method.upper()} {path} define 'type' fuera de 'schema'.")

    return errores
