Corrupted nixpkgs fix that, then test ./change-password.py and set a password than test you form

## Notes

token is a random base64 generated using secrets

salt must be used to prevent hackers using pre-generated password lists
bcrypt is used to slow down a hacker, whereas sha256 is for speed so the opposite of what we want in password encrypting
