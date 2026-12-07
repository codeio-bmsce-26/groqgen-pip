import argparse
import os
import sys

import httpx

DEFAULT_URL = "https://groqgen-server.onrender.com"  # your Render URL


def main():
    p = argparse.ArgumentParser(prog="groqgen")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("-t", "--template", help='e.g. "Write a {tone} poem about {topic}"')
    src.add_argument("-f", "--template-file")
    p.add_argument("-v", "--var", action="append", metavar="KEY=VALUE")
    p.add_argument("-m", "--model", default="llama-3.3-70b-versatile")
    p.add_argument("-s", "--system")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--max-tokens", type=int, default=1024)
    p.add_argument("-o", "--output", help="Save result to this file (default: stdout)")
    p.add_argument("--url", default=os.environ.get("GROQGEN_URL", DEFAULT_URL))
    args = p.parse_args()

    token = os.environ.get("GROQGEN_TOKEN")
    if not token:
        sys.exit("Set the GROQGEN_TOKEN environment variable.")

    template = args.template
    if args.template_file:
        with open(args.template_file, encoding="utf-8") as fh:
            template = fh.read()

    variables = {}
    for pair in args.var or []:
        if "=" not in pair:
            sys.exit(f"Invalid --var '{pair}': expected key=value")
        k, v = pair.split("=", 1)
        variables[k.strip()] = v

    payload = {
        "template": template,
        "variables": variables,
        "system": args.system,
        "model": args.model,
        "temperature": args.temperature,
        "max_tokens": args.max_tokens,
    }

    try:
        r = httpx.post(
            f"{args.url.rstrip('/')}/generate",
            json=payload,
            headers={"X-API-Token": token},
            timeout=120,  # covers Render cold starts
        )
    except httpx.HTTPError as e:
        sys.exit(f"Request failed: {e}")

    if r.status_code != 200:
        sys.exit(f"Server error {r.status_code}: {r.text}")

    text = r.json()["text"]
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"Saved to {args.output}", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()