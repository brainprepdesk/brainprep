Nextflow Execution Guide
========================

This guide provides step-by-step instructions for running ``brainprep`` using
`NextFlow <https://www.nextflow.io/>`_.

Prerequisites
-------------

- Install `NextFlow <https://www.nextflow.io/>`_
- Set up a `Pixi environment <https://pixi.prefix.dev/>`_ (recommended)

Setting Up the Environment
--------------------------

Install Pixi
~~~~~~~~~~~~

If you haven't already installed Pixi, follow the instructions on
the `Pixi documentation <https://pixi.prefix.dev/>`_.

You can define were pixi will install your environments by setting the
following configuration variable:

.. code-block:: bash

    pixi config set --global detached-environments "/tmp/envs"
    pixi show
    pixi config unset --global detached-environments

Create a Pixi Environment
~~~~~~~~~~~~~~~~~~~~~~~~~

1. Navigate to the brainprep root repository folder.
2. Run the following command to set up your environment and start a new shell
   session:

.. code-block:: bash

    pixi shell

Running NextFlow
----------------

With your Pixi environment activated, you can now run NextFlow commands.

Basic Commands
~~~~~~~~~~~~~~

To run ``brainprep``, go to the directory containing the **brainprep.nf**
NextFlow script file and use the following command to list the available
workflows and help:

.. code-block:: bash

    nextflow run brainprep.nf

Running the Quasiraw Workflow
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

To run the quasiraw workflow, adapt the following command:

.. code-block:: bash

    nextflow run brainprep.nf \
        --workflow subject_level_quasiraw \
        --data <CSV_DATA_FILE> \
        --rtype flow \
        --outdir <OUTDIR> \
        --dryrun \
        -profile standard

Using Apptainer Profile
~~~~~~~~~~~~~~~~~~~~~~~

If using an Apptainer profile, you can export the following environment
variables:

.. code-block:: bash

    export APPTAINER_CACHEDIR=<CACHE_DIR>
    export APPTAINER_TMPDIR=<TMP_DIR>
