from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'videomae_inference'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'scripts'), glob('scripts/*.py')),
        (os.path.join('share', package_name, 'scripts'), glob('scripts/*.sh')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ifl_admin',
    maintainer_email='ifl_admin@todo.todo',
    description='VideoMAEV2 inference node for real-time video classification',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'videomae_inference_node = videomae_inference.videomae_inference_node:main',
            'videomae_viewer_node = videomae_inference.videomae_viewer_node:main',
            'rvm_matting_node = videomae_inference.rvm_matting_node:main',
        ],
    },
)
