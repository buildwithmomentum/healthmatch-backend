Thanks for confirming. I’ll look into whether Dropbox Sign’s embedded signing works on the free tier (especially in test mode and development scenarios), and whether it's fully accessible during a Standard plan trial.

I'll also provide step-by-step technical guidance on how to implement embedded signing in a development environment, including test mode usage, API calls, and integration points for the frontend and backend.

I'll get back to you shortly with all the details.


# Dropbox Sign Embedded Signing: Pricing and Test Mode

Dropbox Sign (formerly HelloSign) allows developers on **free accounts** to fully test the embedded signing feature by using **test mode**. Official documentation confirms that *“you can fully test every endpoint and almost feature in the Dropbox Sign API (even from a free account) by setting `test_mode` to `true`”*. In practice, this means you can create embedded signature requests and generate sign URLs in test mode without upgrading to a paid plan. (Test-mode requests are clearly marked “not legally binding” and watermarked, but otherwise function identically to production requests.) A **Standard plan trial** likewise includes embedded signing, since embedded features are part of the Standard tier. In short, both the free sandbox (test-mode) and a Standard-plan trial give you full access to embedded signing APIs for development and testing. (Only *production* (non-test) embedded requests require at least a paid Standard plan.)

# Using Test Mode for Development

* **Enable test mode in your API calls.**  Include `"test_mode": true` in your signature request payload (or use a test-mode toggle in the API console). For example:

  ```json
  {
    "client_id": "...",
    "signers": [ { "email_address":"user@example.com","name":"User","order":0 } ],
    "files": ["./document.pdf"],
    "title": "Test Document",
    "subject": "Please sign",
    "message": "Test mode signing",
    "test_mode": true
  }
  ```

  This creates a request in *test* mode. Dropbox Sign explicitly notes that test-mode lets you “test out Dropbox Sign without getting app approval or setting up payment”.  (All such requests will have a watermark and are not legally binding, and you will see a “Not legally binding” notice in the signer UI.)

* **Domain verification is relaxed in test mode.** By default, embedded signing requires that you create an API App specifying your domain (so the iFrame only runs on that domain). However, in test mode you can skip this restriction. Official docs state you can use `skipDomainVerification` when opening the iFrame for test-mode requests. In other words, during development you can test embedded signing on `localhost` or an unverified domain by passing the `skipDomainVerification: true` option in the client library (see the Client Side section below).

* **Lower rate limits apply.** Note that test mode enforces tighter rate limits (typically 10 requests/minute instead of 100). Also, certain advanced options like SMS-authentication are unavailable in test mode (for example, setting an SMS phone number “is not available in test mode and requires a Standard plan or higher”). In general, though, any endpoint can be invoked in test mode on a free account.

# Templates and Form Fields

* **Create a template in Dropbox Sign with form fields.** Use the Dropbox Sign web dashboard to build a *template* containing your document and the form fields/signature fields you need. You can drag-and-drop text fields, checkbox fields, signature fields, etc., onto the document for each signer. You can also define *custom fields* in the template to be filled by your application when sending (e.g. pre-filled signer name or ID). Templates let you reuse the same document layout and form fields across multiple signing sessions.

* **Custom fields vs. form fields:** In a template you can place *form fields* (which the signer will fill during signing) and *custom fields* (which you populate via the API before sending). As the docs explain, *“templates allow you to specify form fields (text, checkboxes, signatures, etc.) that the signers should fill. But it also offers the possibility to define ‘custom fields’ that will be filled when the request gets sent via the API and will be shown to the signers.”*. For example, you might add a text field called `employee_name` to the template, then set its value via API in your signature request call.

* **Using the API with templates:** To send an embedded request using a template, use the **Create Embedded with Template** endpoint. The API call is `POST /signature_request/create_embedded_with_template`. You must include your API app’s `client_id`, the `template_ids` array, and information about each signer. For example, using the Python SDK:

  ```python
  from dropbox_sign import ApiClient, Configuration, apis, models
  import os

  config = Configuration(username=os.getenv("DS_API_KEY"))
  api_client = ApiClient(configuration=config)
  sig_api = apis.SignatureRequestApi(api_client=api_client)

  # Prepare the embedded template request payload
  data = models.SignatureRequestCreateEmbeddedWithTemplateRequest(
      client_id = os.getenv("DS_CLIENT_ID"),
      template_ids = ["<YOUR_TEMPLATE_ID>"],
      subject = "Purchase Order",
      message = "Please sign this document.",
      signers = [
          models.SubSignatureRequestTemplateSigner(
              email_address="alice@example.com", name="Alice", role="Client", order=0
          )
      ],
      # custom_fields = [...],  # If your template has custom fields to prefill.
      test_mode = True
  )

  response = sig_api.signature_request_create_embedded_with_template(data)
  signature_id = response.signatures[0].signature_id
  print("Signature ID for signer:", signature_id)
  ```

  (This example assumes your template has a role “Client” and possibly some custom fields.) The [API reference](https://developers.hellosign.com/api/reference/operation/signatureRequestCreateEmbeddedWithTemplate) confirms the required fields (client\_id, template\_ids, signers, etc.).

* **Alternatively, sending files directly:** You can also use `signature_request/create_embedded` (without a template) and supply `files` plus explicit form field placement (using `form_fields_per_document`), but using a template is often easier for reuse. If you use form\_fields directly, note there was a known two-dimensional array bug; using templates with custom fields is simpler.

# Generating an Embedded Signing URL

1. **Create the signature request (server side).** As shown above, call either `create_embedded` (with file upload) or `create_embedded_with_template` on the **SignatureRequest** API. Make sure you include `client_id` (your API App’s Client ID) in the payload, and set `test_mode=true`. The response will include a `signature_request_id` and, for each signer, a unique `signature_id`.

2. **Fetch the sign URL for each signer.** For embedded signing, you must turn each signer’s `signature_id` into a one-time `sign_url`. Call the **Embedded** endpoint `GET /embedded/sign_url/{signature_id}`. For example, with the Python SDK:

   ```python
   from dropbox_sign import apis, ApiException

   embedded_api = apis.EmbeddedApi(api_client=api_client)
   try:
       result = embedded_api.embedded_sign_url(signature_id=signature_id)
       sign_url = result.embedded.sign_url
       print("Embedded signing URL:", sign_url)
   except ApiException as e:
       print("Error fetching sign URL:", e)
   ```

   This will return a JSON object containing the temporary `sign_url` (plus an `expires_at` timestamp). You’ll use this URL in your front end to load the signing iFrame. (If you try to reuse a `sign_url` after signing, you’ll get a 409 error – generate a fresh one per session.)

3. **Example combined (Node.js or Python):** In Node, using the official SDK:

   ```js
   const DropboxSign = require('dropbox-sign');
   const client = DropboxSign.createClient({ apiKey: 'YOUR_API_KEY' });
   // Create embedded request (template example)
   const res = await client.signatureRequest.createEmbeddedWithTemplate({
     client_id: 'YOUR_CLIENT_ID',
     template_ids: ['TEMPLATE_ID'],
     signers: [{ role: 'Client', name: 'Alice', email_address: 'alice@example.com', order: 0 }],
     test_mode: 1
   });
   const sigId = res.signature_request.signatures[0].signature_id;
   // Get the sign URL
   const urlRes = await client.embedded.getSignUrl({ signature_id: sigId });
   console.log(urlRes.embedded.sign_url);
   ```

   (Error handling omitted for brevity.)

   Or in Python, as above, you get `sign_url` from `embedded_sign_url()`. Always use the `signature_id` from the signature (not the signature\_request\_id) when calling `/embedded/sign_url`.

# Rendering Embedded Signing in the Frontend

Once you have a `sign_url` for the current signer, your frontend can load it in an iframe. There are two main approaches:

* **Using HelloSign/DropboxSign Embedded library:** Include the HelloSign Embedded JavaScript (via CDN or npm) in your page. Then use it to open the URL in an iFrame. For example:

  ```html
  <!-- Include the HelloSign Embedded.js library -->
  <script src="https://cdn.hellosign.com/public/js/embedded/v2.11.1/embedded.development.js"></script>
  <script>
    function openEmbeddedSigner(signUrl) {
      const client = new HelloSign();
      client.open(signUrl, {
        clientId: "<YOUR_CLIENT_ID>",
        skipDomainVerification: true,  // allow localhost/testing domains
        testMode: true
      });
    }
    // Call openEmbeddedSigner('{{sign_url}}') when ready (replace {{sign_url}} with actual URL).
  </script>
  ```

  The code above (adapted from official examples) creates a `HelloSign` client and opens the `sign_url` in an overlay (iFrame) on your page. Passing `skipDomainVerification: true` lets you run on your dev domain (since you’re in test mode). The library also emits events (loaded, signature\_complete, etc.) which you can listen for to detect when signing finishes.

* **Using a raw `<iframe>`.** As an alternative, you could simply set an `<iframe src="YOUR_SIGN_URL"></iframe>`, but using the official client ensures proper sizing, responsiveness, and event handling. If you do use an iframe directly, make sure it’s on the same (verified or localhost) domain to avoid mixed-content or clickjacking issues.

Either way, when the user signs in the iFrame, they stay on your site. You can hide navigation and focus on the iframe, providing a seamless UX. (Remember to include the HelloSign logo or link as required by their terms, unless you’re on a Premium plan that allows white-labeling.)

# Handling Webhooks and Retrieving Signed Data

To know when a document is signed (and to retrieve any filled form fields), set up a webhook (callback URL) in Dropbox Sign:

* **Choose account-level or app-level callbacks.** You can register a callback URL either in your Dropbox Sign account settings (account callback) or within your API app settings (app callback). Either way, Dropbox Sign will POST JSON to your URL whenever certain events occur.

* **Subscribe to events.** At minimum, listen for the `signature_request_all_signed` event, which fires when all signers have finished signing. (If you want each signer individually, also `signature_request_signed`.) The payload will contain the completed signature request data.

* **Parse the webhook JSON.** Dropbox Sign sends events as multipart POSTs (or JSON) containing an `event` object and a `signature_request` object (as shown in the API documentation). For example:

  ```json
  {
    "event": {
      "event_type": "signature_request_all_signed",
      "event_time": 163...,
      // ...
    },
    "signature_request": {
      "signature_request_id": "...",
      "signatures": [ /* ... */ ],
      "files_url": "...",
      "response_data": [ /* ... */ ],
      // ...
    }
  }
  ```

  The key piece for form fields is `signature_request.response_data`. This is *an array of form-field objects* (name, type, value) representing each field the signers filled in. (If you used template custom fields, those values appear under `signature_request.custom_fields` instead.)

* **Example webhook handler (Python Flask):**

  ```python
  from flask import Flask, request, abort
  import json

  app = Flask(__name__)

  @app.route('/webhook', methods=['POST'])
  def webhook():
      payload = json.loads(request.form.get('json'))
      event_type = payload['event']['event_type']
      sig_req = payload['signature_request']
      if event_type == 'signature_request_all_signed':
          # All signers done; process the data
          form_fields = sig_req.get('response_data', [])
          for field in form_fields:
              print(f"Field {field['name']}: {field['value']}")
          # Download the final PDF if needed:
          download_url = sig_req['files_url']
          # ... fetch and store the document ...
      return '', 200
  ```

  (In practice you’ll verify the event hash and handle retries, etc.) The Dropbox Sign docs note you can use either account- or app-level callbacks to receive these events.

* **Getting the signed documents:** When `signature_request_all_signed` occurs, the final PDF is ready. You can download it via the API endpoint `/signature_request/files/{signature_request_id}` or use the `files_url` from the webhook payload. Include your API key (or SDK call) to fetch the file. This ensures you have a copy of the signed document.

# Best Practices and Limits

* **App approval (production only):** For production use, you must have your API app approved by Dropbox Sign. Until then, any embedded signing will show a banner like “This document is not legally binding”. Test mode bypasses this requirement, but remember to request app approval before going live.

* **Domain verification (production only):** In live mode, embedded signing can only occur on your approved domain (and subdomains). During development (test mode), you can set `skipDomainVerification: true` as shown above. In production, ensure the domain you use for the iFrame matches the one you configured in your API app.

* **Rate limits:** In test mode, the default rate limit is **10 requests/minute**. Plan your integration accordingly. On paid plans, the limit is higher (100/min). Also note any “higher tier” endpoints (like bulk send or eID) have their own limits.

* **Data visibility:** Test-mode signature requests will appear in the Dropbox Sign account of both the sender and signers. Use dummy email addresses or accounts during testing to avoid confusion.

* **Trial accounts:** A Standard plan trial grants the same API capabilities as a paid Standard subscription, so nothing new is blocked during the trial. Just be aware that once the trial ends, any production (non-test) requests will require a paid plan or will be blocked with a 402 error. You can always continue using test\_mode for development even without a paid plan.

* **Logging and troubleshooting:** Always log API responses (especially errors). For example, a 409 on `embedded/sign_url` means you’re trying to reuse a URL. Use the status endpoint (`GET /signature_request/{id}`) to check request state if needed. Dropbox Sign’s API console and developer dashboard are also useful for inspecting requests and events during development.

By following these steps and using the official APIs and client libraries, you can implement embedded signing on Dropbox Sign in a dev/test environment for free. The key steps are enabling test mode, creating a templated signature request, generating the `sign_url`, embedding it on the front end, and then handling webhooks to finish processing once signing is complete. The [Dropbox Sign developer docs](https://developers.hellosign.com/) provide detailed reference for each API call, and the above guide highlights the complete end-to-end flow.

**Sources:** Official Dropbox Sign documentation and tutorials.
