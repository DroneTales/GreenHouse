// =============================================================================
//  Global variables.

// When non-null, indicates we are editing an existing sensor (stores its ID).
// When null, the form is in "Add new sensor" mode.
let editingSensorId = null;

// =============================================================================
// HTTP error messages.

async function readErrorMessage(resp)
{
    const contentType = resp.headers.get('Content-Type') || '';
    if (contentType.includes('application/json'))
    {
        try
        {
            const data = await resp.json();
            if (data && data.error)
                return data.error;
        }
        catch (err)
        {
            // Fall back to the HTTP status.
        }
    }

    return `HTTP ${resp.status} ${resp.statusText}`.trim();
}

// =============================================================================


// =============================================================================
// Sensor List.

/**
 * Fetches the full list of sensors from the API and renders them into the
 * table with ID, name, and action buttons (Edit / Delete).
 * @throws Will throw if the network request fails.
 */
async function loadSensors()
{
    const resp = await fetch('/api/sensors');
    if (!resp.ok)
        throw new Error(await readErrorMessage(resp));

    const sensors = await resp.json();
    const tbody = document.querySelector('#sensors-table tbody');
    // Clear any existing rows.
    tbody.innerHTML = '';

    sensors.forEach(sensor =>
        {
            const row = document.createElement('tr');

            const idCell = document.createElement('td');
            idCell.textContent = sensor.id;

            const nameCell = document.createElement('td');
            nameCell.textContent = sensor.name;

            const editBtn = document.createElement('button');
            editBtn.className = 'edit-btn';
            editBtn.textContent = 'Edit';
            editBtn.addEventListener('click', () =>
                {
                    startEdit(sensor.id, sensor.name);
                }
            );

            const deleteBtn = document.createElement('button');
            deleteBtn.className = 'delete-btn';
            deleteBtn.textContent = 'Delete';
            deleteBtn.addEventListener('click', () =>
                {
                    deleteSensor(sensor.id);
                }
            );

            const actionsCell = document.createElement('td');
            actionsCell.append(editBtn, deleteBtn);

            row.append(idCell, nameCell, actionsCell);
            tbody.appendChild(row);
        }
    );
}

// =============================================================================


function loadSensorsSafe()
{
    loadSensors().catch(err =>
        {
            console.error(err);
            alert(err.message);
        }
    );
}

// =============================================================================
// Form Mode Management (Add vs. Edit).

/**
 * Switches the form into "edit" mode for a specific sensor.
 * Pre-fills the form fields, makes the ID read-only, and shows the cancel button.
 * @param {string} id - The sensor ID being edited.
 * @param {string} name - The current sensor name.
 */
function startEdit(id, name)
{
    editingSensorId = id;
    document.getElementById('sensor-id').value = id;
    document.getElementById('sensor-name').value = name;
    // ID cannot be changed during edit.
    document.getElementById('sensor-id').readOnly = true;
    document.getElementById('form-title').textContent = 'Edit Sensor';
    document.getElementById('form-submit-btn').textContent = 'Update';
    document.getElementById('cancel-edit-btn').style.display = 'inline-block';
}

/**
 * Resets the form back to "add new sensor" mode.
 * Clears all fields, re-enables the ID input, and hides the cancel button.
 */
function cancelEdit()
{
    editingSensorId = null;
    document.getElementById('sensor-id').value = '';
    document.getElementById('sensor-name').value = '';
    // Allow entering a new ID.
    document.getElementById('sensor-id').readOnly = false;
    document.getElementById('form-title').textContent = 'Add New Sensor';
    document.getElementById('form-submit-btn').textContent = 'Add Sensor';
    document.getElementById('cancel-edit-btn').style.display = 'none';
}

// =============================================================================


// =============================================================================
// Form Submission (Create / Update).

/**
 * Handles the form submit event. Determines whether to create a new sensor or
 * update an existing one based on the editingSensorId global.
 * @param {Event} event - The form submit event.
 */
async function handleFormSubmit(event)
{
    event.preventDefault();
    const id = document.getElementById('sensor-id').value;
    const name = document.getElementById('sensor-name').value.trim();

    if (!id || !name)
    {
        alert('Both ID and name are required.');
        return;
    }

    // Determine URL and HTTP method based on whether we are editing.
    const url = editingSensorId ? `/api/sensors/${editingSensorId}` : '/api/sensors';
    const method = editingSensorId ? 'PUT' : 'POST';
    // For editing, only send the name; for creation, send both id and name.
    const payload = editingSensorId ? { name } : { id: parseInt(id), name };

    try
    {
        const resp = await fetch(url,
            {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }
        );
        if (!resp.ok)
        {
            alert(await readErrorMessage(resp));
            return;
        }

        // Success: reset form and refresh the table.
        cancelEdit();
        loadSensorsSafe();
    }
    catch(err)
    {
        console.error(err);
        alert('Network error');
    }
}

// =============================================================================


// =============================================================================
// Delete Sensor.

/**
 * Sends a DELETE request for the given sensor ID after user confirmation.
 * @param {string} id - The ID of the sensor to delete.
 */

async function deleteSensor(id)
{
    if (!confirm(`Delete sensor ID ${id}?`))
        return;
    
    try
    {
        const resp = await fetch(`/api/sensors/${id}`, { method: 'DELETE' });
        if (!resp.ok)
        {
            alert(await readErrorMessage(resp));
            return;
        }

        // Refresh table to reflect the deletion.
        loadSensorsSafe();
    }
    catch(err)
    {
        console.error(err);
        alert('Network error');
    }
}

// =============================================================================


// =============================================================================
// Initialisation on Page Load.

document.addEventListener('DOMContentLoaded', () =>
    {
        // Bind form submit and cancel button events.
        document.getElementById('sensor-form').addEventListener('submit', handleFormSubmit);
        document.getElementById('cancel-edit-btn').addEventListener('click', cancelEdit);

        // Load the initial sensor list.
        loadSensorsSafe();
    }
);

// =============================================================================
