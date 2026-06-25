from setuptools import find_packages, setup

setup(
    name="style_material_generator",
    version="1.0.0",
    description="Generate VMD/PyMOL/Chimera molecular style packs from an image.",
    author="Code With Stuart",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=["numpy>=1.21", "Pillow>=9.0", "scikit-learn>=1.0"],
    entry_points={
        "console_scripts": [
            "style-material-generator=style_material_generator.cli:main",
        ],
    },
)
