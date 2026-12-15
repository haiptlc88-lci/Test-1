name: Build Core
on: [workflow_dispatch, push]
jobs:
  core:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '8'
      - run: git clone --depth 1 --branch 1.53 https://github.com/TASEmulators/freej2me-plus fj
      - run: cd fj && python3 ../patch.py && ant -noinput
      - uses: actions/upload-artifact@v4
        with:
          name: loi_go_chu
          path: fj/build/freej2me_plus.jar
