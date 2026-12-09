## Notes

token is a random base64 generated using secrets

salt must be used to prevent hackers using pre-generated password lists
bcrypt is used to slow down a hacker, whereas sha256 is for speed so the opposite of what we want in password encrypting

## Plan

So you have to sync the blogs between backend and frontend how

well don't reload whenever something is updated, instead just keep the state with yourself (perhaps even store it in localhost to prevent reloads from changing it or find another way)
then when the user is done changing they can commmit the changes, using a commit button, that syncs the blogs, and there can also be a discard button to discard the changes

## Problems

Unused images are not being cleared, You can't just clear an image when it's changed, as other blogs might be using it to. 

Options
1. In each /edit-card run, check if the changed thumbnail is used in any other blog, if not then clear it
2. clear unused images after every 10 edit-card operations or something

Evaluate which one is more performant

## TODO

test if pushing stdin is getting ignored, and see if the pushing blogs also work
then also update submodules inside aimik-website
then you can start working on adding blogs
