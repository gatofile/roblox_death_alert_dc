import io
import json
import unittest
from unittest.mock import patch, MagicMock

from services import VERSION, REPOSITORY, RELEASE_API, validate, send, newer_release, check_update


def release(version):
    tag = "v"+version
    name = f"RobloxDeathAlert-{version}.exe"
    return {"tag_name":tag,"draft":False,"prerelease":False,"assets":[
        {"name":name,"state":"uploaded","browser_download_url":f"https://github.com/{REPOSITORY}/releases/download/{tag}/{name}"}]}


class ServiceTests(unittest.TestCase):
    def test_everyone_payload(self):
        with patch("services.urllib.request.urlopen") as post:
            post.return_value.__enter__.return_value.status = 204
            send("https://discord.com/api/webhooks/123/fake-token","Possible death")
            request = post.call_args.args[0]
            self.assertEqual(request.method,"POST")
            self.assertEqual(json.loads(request.data),{
              "content":"@everyone Possible death","allowed_mentions":{"parse":["everyone"]}})
    def test_invalid_webhook(self):
        for url in ["http://discord.com/api/webhooks/1/t","https://evil.example/api/webhooks/1/t","https://discord.com/api/webhooks/1"]:
            with self.assertRaises(ValueError): validate(url)
    def test_release_versions(self):
        self.assertIsNone(newer_release(release("0.2.00")))
        self.assertIsNone(newer_release(release(VERSION)))
        self.assertEqual(newer_release(release("0.2.02"))[0],"0.2.02")
        self.assertEqual(newer_release(release("0.10.00"))[0],"0.10.00")
    def test_untrusted_or_missing_download(self):
        data=release("0.2.02")
        data["assets"][0]["browser_download_url"]="https://example.com/fake.exe"
        with self.assertRaises(ValueError): newer_release(data)
        data["assets"]=[]
        with self.assertRaises(ValueError): newer_release(data)
    def test_prerelease(self):
        data=release("0.2.02");data["prerelease"]=True
        self.assertIsNone(newer_release(data))
    def test_api_request(self):
        with patch("services.urllib.request.urlopen") as get:
            get.return_value.__enter__.return_value=io.BytesIO(json.dumps(release("0.2.02")).encode())
            self.assertEqual(check_update()[0],"0.2.02")
            self.assertEqual(get.call_args.args[0].full_url,RELEASE_API)


if __name__=="__main__":
    unittest.main()
