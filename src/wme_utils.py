from wme.modules.api.api_client import Client, Request, Filter
from wme.modules.auth.auth_client import AuthClient
from cache import cache
_client = None

def get_client():
    global _client
    if _client is None:
        auth = AuthClient()
        token = auth.get_access_token()
        client = Client(rate_limit_per_second=1)
        client.set_access_token(token)
        _client = client
    return _client


@cache()
def get_infobox(name:str):

    print(f"Getting infobox for : {name}")

    client = get_client()

    request = Request(
        filters=[Filter("in_language.identifier", "fr")],
        fields=["infoboxes"])

    res = client.get_structured_contents(name, request)
    if len(res) == 0 :
        return None

    infoboxes = res[0].get("infoboxes", [])

    if len(infoboxes) == 0:
        return None

    return infoboxes[0]


