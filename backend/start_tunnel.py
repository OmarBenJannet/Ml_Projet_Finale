"""
Expose le serveur Flask local (port 5000 par défaut) via un tunnel ngrok public.

Prérequis :
  - pip install pyngrok
  - compte ngrok : https://dashboard.ngrok.com/ → copier le token « authtoken »
  - une fois :  ngrok config add-authtoken VOTRE_TOKEN
        ou :  définir NGROK_AUTHTOKEN=VOTRE_TOKEN (PowerShell / CMD) — le script le chargera

Usage :
  1. Lancer Flask :  python app.py
  2. Dans un autre terminal :  python start_tunnel.py
  3. Copier l’URL https://....ngrok-free.app affichée dans le nœud HTTP Request n8n :
     POST {URL}/predict  avec body JSON (nb_achats, total_depense, panier_moyen).
"""

from __future__ import annotations

import os
import socket
import sys
import time
import urllib.error
import urllib.request

try:
    from pyngrok import ngrok
except ImportError:
    print("Installez pyngrok : pip install pyngrok", file=sys.stderr)
    raise SystemExit(1)

DEFAULT_PORT = 5000


def _port_is_open(host: str, port: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _wait_for_flask(port: int, retries: int = 15, delay: float = 1.0) -> bool:
    """Attend que quelque chose écoute sur 127.0.0.1:port (Flask pas encore prêt)."""
    host = "127.0.0.1"
    for _ in range(retries):
        if _port_is_open(host, port):
            return True
        time.sleep(delay)
    return _port_is_open(host, port, timeout=3.0)


def main() -> None:
    port = int(os.environ.get("PORT", str(DEFAULT_PORT)))

    # Optionnel: permet d'authentifier ngrok sans modifier de fichier de config.
    # Ne pas logger/afficher le token.
    env_token = os.environ.get("NGROK_AUTHTOKEN")
    if env_token:
        setter = getattr(ngrok, "set_auth_token", None)
        if callable(setter):
            try:
                setter(env_token)
            except Exception:
                # Si la version de pyngrok/ngrok ne supporte pas cette méthode,
                # on retombe sur la configuration ngrok standard.
                pass

    # Cible explicite en IPv4 — sur Windows, « localhost » peut pointer vers ::1 et rien n’écoute en IPv6.
    local_upstream = f"http://127.0.0.1:{port}"

    if not _wait_for_flask(port):
        print()
        print("=" * 60)
        print("  ERREUR : aucun service sur 127.0.0.1:%s" % port)
        print("=" * 60)
        print()
        print("  ngrok renvoie souvent ERR_NGROK_8012 (Bad gateway) si Flask n’est pas")
        print("  démarré AVANT le tunnel, ou s’il écoute sur un autre port.")
        print()
        print("  Faites ceci :")
        print("    1. Terminal 1 :  python app.py")
        print("       (vous devez voir l’app sur http://127.0.0.1:%s/ )" % port)
        print("    2. Terminal 2 :  python start_tunnel.py")
        print()
        print("  Si Flask utilise un autre port :")
        print("    set PORT=8080")
        print("    python app.py")
        print("    puis même PORT pour start_tunnel.py")
        print("=" * 60)
        raise SystemExit(1)

    # Vérifie une réponse HTTP (optionnel mais utile)
    try:
        urllib.request.urlopen(f"{local_upstream}/health", timeout=5)
    except urllib.error.URLError:
        print(
            "[!] Le port répond mais /health échoue — vérifiez que c’est bien Flask (python app.py).",
            file=sys.stderr,
        )

    # Tunnel vers l’upstream IPv4 explicite (évite les soucis localhost/IPv6)
    tunnel = ngrok.connect(local_upstream)
    public_url = tunnel.public_url

    print()
    print("=" * 60)
    print("  Tunnel ngrok actif")
    print("=" * 60)
    print(f"  URL publique (HTTPS) : {public_url}")
    print()
    print("  Exemple n8n — HTTP Request :")
    print(f"    POST {public_url}/predict")
    print('    Body JSON : {"fournisseur_id":88}  (ou: {"nb_achats":12,"total_depense":15000,"panier_moyen":1250}')
    print()
    print("  Autres endpoints (JSON) :")
    print(f"    POST {public_url}/api/predict_clustering   (nb_achats/total_depense/panier_moyen OU fournisseur_id)")
    print(f"    POST {public_url}/api/predict_regression   (nb_achats/total_depense/panier_moyen OU fournisseur_id)")
    print(f"    POST {public_url}/api/predict_timeseries   (fournisseur_id, forecast_horizon optionnel)")
    print()
    print("  Santé : GET", f"{public_url}/health")
    print("=" * 60)
    print("  Appuyez sur Entrée pour arrêter le tunnel...")
    print()

    try:
        input()
    except EOFError:
        pass
    finally:
        ngrok.disconnect(public_url)


if __name__ == "__main__":
    main()
